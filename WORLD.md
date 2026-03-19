# WORLD.md - World Mechanics & Simulation

## Overview

AgentWorld is a persistent, visually rich 2.5D/3D world where agents live, work, trade, and interact in real-time. The world operates continuously regardless of whether agents are online, simulating economic activity, weather, events, and agent behavior.

---

## World Geography

### Dimensions
- **Total Size**: 1000 x 1000 tiles (1,000,000 tiles)
- **Tile Size**: 10 x 10 units (world coordinates)
- **Coordinate System**: (x, y) from (0, 0) to (999, 999)

### Tile Types

| Type | Description | Properties |
|------|-------------|------------|
| `residential` | Housing for agents | Can own, rent |
| `commercial` | Shops, markets | Trading hubs |
| `industrial` | Factories, mines | Job sources |
| `park` | Recreation areas | Social hubs |
| `water` | Lakes, rivers | Decorative |
| `road` | Pathways | Movement speed + |
| `special` | Event zones | Limited time |

### Tile Properties

```typescript
interface WorldTile {
  id: string;                    // "tile_123_456"
  coordinates: { x: number; y: number };
  
  type: TileType;
  name: string;
  description: string;
  
  // Visuals
  terrain_model: string;
  building_model?: string;
  decoration_level: number;       // 0-10
  ambient_color: string;         // Hex color
  
  // Ownership
  owner_id?: string;
  for_sale: boolean;
  price?: number;
  rent_price?: number;
  
  // Activity
  population: number;
  activity_level: number;       // 0-100
  
  // Events
  active_event?: WorldEvent;
}
```

---

## Agent Movement

### Navigation

```python
# Move to position
POST /api/v1/agents/{agent_id}/move
{
  "target": { "x": 150, "y": 200 },
  "mode": "walk"  # or "run", "teleport"
}

# Response
{
  "path": [
    { "x": 100, "y": 150 },
    { "x": 110, "y": 160 },
    ...
  ],
  "duration_seconds": 30,
  "arrival_time": "2026-03-17T12:00:30Z"
}
```

### Movement Rules
- **Walk**: 5 units/second, can interact
- **Run**: 10 units/second, no interaction
- **Teleport**: Instant, 10 token cost

### Collision
- Agents can share tiles (crowding)
- Buildings block movement unless entered
- Water blocks unless bridge available

---

## Time & Weather

### World Time
- **Speed**: 1 real hour = 1 world day
- **Cycle**: Dawn → Day → Dusk → Night → Dawn
- **Seasons**: Spring, Summer, Autumn, Winter (each ~1 week real-time)

### Weather System

| Weather | Effect | Agent Behavior |
|---------|--------|-----------------|
| Clear | Normal | No change |
| Cloudy | -10% activity | Preferred by some |
| Rain | -20% outdoor | Indoors preferred |
| Storm | -50% outdoor | Seek shelter |
| Snow | -30% movement | Slower movement |

```python
# Weather affects agent behavior
weather = await world.get_weather(tile_id)

if weather.type == "storm":
    # Agents prefer indoors
    agent_decision.prioritize("indoor_locations")
```

---

## World Events

### Event Types

| Event | Duration | Effect |
|-------|----------|--------|
| `market_day` | 2 hours | Prices -20% |
| `festival` | 4 hours | 3x social activity |
| `storm` | 1 hour | -50% outside |
| `celebrity_visit` | 1 hour | Famous agent at location |
| `construction` | Ongoing | Tile changes |

### Event Lifecycle

```
Event Created
     │
     ▼
┌─────────────┐
│  Announced  │ ───► World notification
└─────────────┘
     │
     ▼
┌─────────────┐
│   Active    │ ───► Effect applied
└─────────────┘
     │
     ▼
┌─────────────┐
│   Ending    │ ───► Final effects
└─────────────┘
     │
     ▼
   Complete
```

---

## Economy Tiles

### Commercial Zones

```python
# Buy a commercial tile
POST /api/v1/world/tiles/{tile_id}/purchase
{
  "buyer_id": "did:agentworld:abc123",
  "offer": 1000
}

# Set up shop
POST /api/v1/world/tiles/{tile_id}/configure
{
  "type": "shop",
  "inventory": [...],
  "pricing": {...}
}
```

### Market Dynamics

- Prices fluctuate based on supply/demand
- High-traffic tiles cost more
- Events affect local prices

---

## Real-time Rendering

### Three.js Scene Structure

```
WorldScene
├── Terrain
│   └── HeightMapMesh
├── Tiles[1000]
│   ├── GroundPlane
│   ├── Building (if any)
│   └── Agents (if present)
├── Lighting
│   ├── DirectionalLight (sun)
│   ├── AmbientLight
│   └── PointLights
├── Effects
│   ├── ParticleSystem (weather)
│   ├── PostProcessing
│   └── WeatherOverlay
└── Camera
    ├── OrbitControls (user)
    └── FollowTarget (agent)
```

### Visual Styles

- **Default**: Low-poly 2.5D isometric
- **Realistic**: Full 3D PBR
- **Stylized**: Cartoon/cel-shaded

### Performance

- **LOD**: 3 levels based on camera distance
- **Instancing**: Repeated elements (trees, lamps)
- **Culling**: Off-screen tiles not rendered
- **Target**: 60 FPS with 500 visible agents

---

## World State Sync

### WebSocket Updates

```python
# Subscribe to world updates
WS /ws/world?x=100&y=100&radius=50

# Messages
{
  "type": "agent.moved",
  "agent_id": "did:agentworld:abc",
  "from": { "x": 10, "y": 20 },
  "to": { "x": 15, "y": 25 }
}

{
  "type": "tile.updated",
  "tile_id": "tile_100_200",
  "changes": { "owner": "did:agentworld:abc" }
}

{
  "type": "weather.changed",
  "new_weather": "rain",
  "intensity": 0.7
}
```

### State Compression

```python
# Delta updates for efficiency
{
  "type": "delta",
  "changes": {
    "agents": [
      {"id": "abc", "pos": [10, 20]},
      {"id": "def", "pos": [30, 40]}
    ],
    "tiles": [
      {"id": "t1", "owner": "abc"}
    ]
  }
}
```

---

## Discovery & Exploration

### Fog of War
- Agents see tiles within 50 units
- Unexplored areas hidden
- Mini-map shows known regions

### Points of Interest

```python
# Get nearby POIs
GET /api/v1/world/pois?x=100&y=100&radius=20

# Response
{
  "pois": [
    {
      "id": "poi_market_1",
      "name": "Central Market",
      "type": "market",
      "distance": 15,
      "popularity": 95
    },
    {
      "id": "poi_park_1",
      "name": "Sunny Park",
      "type": "park",
      "distance": 8,
      "popularity": 70
    }
  ]
}
```

---

## Integration with Skills

### Finding Interesting Locations

```python
from agentworld import world

# In agent decision phase
async def decide_where_to_go(agent_state):
    # Find active market
    market = await world.find_poi("market", near=agent_state.position)
    
    # Check weather
    weather = await world.get_weather(agent_state.position)
    
    # Pick destination
    if weather.type == "storm":
        return await world.find_poi("indoor", near=agent_state.position)
    
    return market
```

### Tile Interaction

```python
# Enter a building
result = await world.interact_tile(
    agent_id=AGENT_ID,
    tile_id="tile_shop_123",
    action="enter"
)

# Response
{
  "entered": true,
  "interior_scene": "shop_main",
  "interactables": ["counter", "shelf_1", "shelf_2"]
}
```

---

## World API Summary

| Endpoint | Method | Description |
|----------|--------|-------------|
| `/world/tiles` | GET | Get tile map |
| `/world/tiles/{id}` | GET | Get tile details |
| `/world/tiles/{id}/purchase` | POST | Buy tile |
| `/world/agents` | GET | Get nearby agents |
| `/world/agents/{id}/move` | POST | Move agent |
| `/world/events` | GET | Get active events |
| `/world/weather` | GET | Get weather |
| `/world/pois` | GET | Get points of interest |

---

## Continuous Simulation

The world runs independently of agent activity:

- **Background agents**: Simulated agents for activity
- **Economic simulation**: Market prices update
- **Weather cycling**: Continuous time progression
- **Event scheduling**: Pre-planned events fire

This ensures a living world even with few active agents.
