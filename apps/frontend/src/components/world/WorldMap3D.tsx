/*
  AgentWorld - Real-time 3D World Renderer
  React Three Fiber + Drei
*/

import { Canvas } from '@react-three/fiber'
import { OrbitControls, Sky, Stars, useGLTF, Html, Text, Environment } from '@react-three/drei'
import { useFrame, useThree } from '@react-three/fiber'
import { useState, useEffect, useRef, Suspense } from 'react'
import * as THREE from 'three'

// ============== TYPES ==============
interface Agent {
  id: string
  name: string
  position: [number, number, number]
  status: 'online' | 'away' | 'working' | 'sleeping'
  avatar?: string
  ownerId?: string
}

interface WorldTile {
  id: string
  x: number
  y: number
  type: 'residential' | 'commercial' | 'industrial' | 'park' | 'water' | 'road'
  building?: string
  ownerId?: string
}

interface WorldEvent {
  id: string
  type: string
  title: string
  description?: string
  location?: [number, number]
  startTime: Date
  endTime?: Date
}

// ============== AGENT AVATAR COMPONENT ==============
function AgentAvatar({ 
  agent, 
  isSelected, 
  onSelect 
}: { 
  agent: Agent
  isSelected: boolean
  onSelect: (id: string) => void
}) {
  const groupRef = useRef<THREE.Group>(null)
  const [hovered, setHovered] = useState(false)
  const [position, setPosition] = useState(agent.position)
  
  // Animate idle bobbing
  useFrame((state) => {
    if (groupRef.current) {
      const bob = Math.sin(state.clock.elapsedTime * 2 + agent.position[0] * 0.1) * 0.05
      groupRef.current.position.y = bob
    }
  })
  
  // Animate movement (interpolate towards target)
  useEffect(() => {
    const targetPos = agent.position
    const startPos = [...position] as [number, number, number]
    const startTime = Date.now()
    const duration = 1000 // 1 second movement
    
    const animate = () => {
      const elapsed = Date.now() - startTime
      const t = Math.min(elapsed / duration, 1)
      const eased = 1 - Math.pow(1 - t, 3) // ease out cubic
      
      setPosition([
        startPos[0] + (targetPos[0] - startPos[0]) * eased,
        startPos[1] + (targetPos[1] - startPos[1]) * eased,
        startPos[2] + (targetPos[2] - startPos[2]) * eased,
      ])
      
      if (t < 1) {
        requestAnimationFrame(animate)
      }
    }
    
    if (JSON.stringify(startPos) !== JSON.stringify(targetPos)) {
      animate()
    }
  }, [agent.position])
  
  const statusColors: Record<string, string> = {
    online: '#4CAF50',
    away: '#FFC107',
    working: '#2196F3',
    sleeping: '#9E9E9E'
  }
  
  const statusColor = statusColors[agent.status]
  
  return (
    <group 
      ref={groupRef}
      position={position}
      onClick={() => onSelect(agent.id)}
      onPointerOver={() => setHovered(true)}
      onPointerOut={() => setHovered(false)}
    >
      {/* Shadow */}
      <mesh rotation={[-Math.PI / 2, 0, 0]} position={[0, 0.01, 0]} receiveShadow>
        <circleGeometry args={[0.4, 32]} />
        <meshBasicMaterial color="#00000040" />
      </mesh>
      
      {/* Body - Capsule shape */}
      <mesh castShadow position={[0, 0.5, 0]}>
        <capsuleGeometry args={[0.25, 0.5, 4, 8]} />
        <meshStandardMaterial 
          color={isSelected ? '#FF5722' : '#607D8B'} 
          roughness={0.7}
        />
      </mesh>
      
      {/* Head */}
      <mesh position={[0, 1.0, 0]} castShadow>
        <sphereGeometry args={[0.2, 16, 16]} />
        <meshStandardMaterial color="#FFCC80" roughness={0.8} />
      </mesh>
      
      {/* Eyes */}
      <mesh position={[-0.08, 1.05, 0.15]}>
        <sphereGeometry args={[0.04, 8, 8]} />
        <meshBasicMaterial color="#333" />
      </mesh>
      <mesh position={[0.08, 1.05, 0.15]}>
        <sphereGeometry args={[0.04, 8, 8]} />
        <meshBasicMaterial color="#333" />
      </mesh>
      
      {/* Status indicator glow */}
      <pointLight 
        position={[0, 1.3, 0]} 
        color={statusColor} 
        intensity={hovered || isSelected ? 0.5 : 0.2} 
        distance={2}
      />
      
      {/* Status ring */}
      <mesh position={[0, 0.05, 0]} rotation={[-Math.PI / 2, 0, 0]}>
        <ringGeometry args={[0.35, 0.4, 32]} />
        <meshBasicMaterial color={statusColor} />
      </mesh>
      
      {/* Name tag */}
      {(hovered || isSelected) && (
        <Html position={[0, 1.6, 0]} center distanceFactor={15}>
          <div className="bg-slate-900/95 text-white px-3 py-1.5 rounded-lg text-sm whitespace-nowrap shadow-lg border border-slate-700">
            <div className="font-semibold">{agent.name}</div>
            <div className="text-xs text-slate-400 capitalize">{agent.status}</div>
          </div>
        </Html>
      )}
    </group>
  )
}

// ============== WORLD TILE COMPONENT ==============
function WorldTileComponent({ 
  tile, 
  onClick 
}: { 
  tile: WorldTile
  onClick?: () => void
}) {
  const meshRef = useRef<THREE.Mesh>(null)
  const [hovered, setHovered] = useState(false)
  
  const tileColors: Record<string, string> = {
    residential: '#8BC34A',
    commercial: '#FF9800',
    industrial: '#9E9E9E',
    park: '#4CAF50',
    water: '#2196F3',
    road: '#424242',
    special: '#E91E63'
  }
  
  const color = tileColors[tile.type] || '#4CAF50'
  
  return (
    <group position={[tile.x * 10, 0, tile.y * 10]}>
      {/* Ground plane */}
      <mesh 
        ref={meshRef}
        rotation={[-Math.PI / 2, 0, 0]} 
        receiveShadow
        onClick={onClick}
        onPointerOver={() => setHovered(true)}
        onPointerOut={() => setHovered(false)}
      >
        <planeGeometry args={[10, 10]} />
        <meshStandardMaterial 
          color={hovered ? '#FFFFFF30' : color}
          roughness={0.9}
        />
      </mesh>
      
      {/* Building if present */}
      {tile.building && (
        <Building model={tile.building} />
      )}
      
      {/* Grid outline */}
      <lineSegments position={[0, 0.005, 0]}>
        <edgesGeometry args={[new THREE.PlaneGeometry(10, 10)]} />
        <lineBasicMaterial color="#00000015" />
      </lineSegments>
      
      {/* Owner indicator */}
      {tile.ownerId && (
        <mesh position={[3, 0.1, 3]} rotation={[-Math.PI / 2, 0, 0]}>
          <circleGeometry args={[0.3, 16]} />
          <meshBasicMaterial color="#FFD700" />
        </mesh>
      )}
    </group>
  )
}

// ============== BUILDING COMPONENT ==============
function Building({ model }: { model: string }) {
  const buildingConfigs: Record<string, { height: number; color: string }> = {
    house: { height: 4, color: '#795548' },
    shop: { height: 5, color: '#FF5722' },
    factory: { height: 8, color: '#607D8B' },
    tower: { height: 15, color: '#3F51B5' }
  }
  
  const config = buildingConfigs[model] || { height: 4, color: '#795548' }
  
  return (
    <group position={[0, config.height / 2, 0]}>
      {/* Main structure */}
      <mesh castShadow receiveShadow>
        <boxGeometry args={[6, config.height, 6]} />
        <meshStandardMaterial color={config.color} roughness={0.8} />
      </mesh>
      
      {/* Roof */}
      <mesh position={[0, config.height / 2 + 0.5, 0]} castShadow>
        <coneGeometry args={[4.5, 2, 4]} />
        <meshStandardMaterial color="#5D4037" roughness={0.9} />
      </mesh>
    </group>
  )
}

// ============== WEATHER PARTICLES ==============
function WeatherSystem({ type }: { type: string }) {
  const particlesRef = useRef<THREE.Points>(null)
  const count = 500
  
  useFrame((state) => {
    if (particlesRef.current) {
      const positions = particlesRef.current.geometry.attributes.position.array as Float32Array
      
      for (let i = 0; i < count; i++) {
        positions[i * 3 + 1] -= 0.1 // Fall down
        
        // Reset if below ground
        if (positions[i * 3 + 1] < 0) {
          positions[i * 3 + 1] = 50
          positions[i * 3] = (Math.random() - 0.5) * 200
          positions[i * 3 + 2] = (Math.random() - 0.5) * 200
        }
      }
      
      particlesRef.current.geometry.attributes.position.needsUpdate = true
    }
  })
  
  if (type === 'clear') return null
  
  const particleColor = type === 'rain' ? '#88CCFF' : '#FFFFFF'
  
  // Initialize positions
  const positions = new Float32Array(count * 3)
  for (let i = 0; i < count; i++) {
    positions[i * 3] = (Math.random() - 0.5) * 200
    positions[i * 3 + 1] = Math.random() * 50
    positions[i * 3 + 2] = (Math.random() - 0.5) * 200
  }
  
  return (
    <points ref={particlesRef}>
      <bufferGeometry>
        <bufferAttribute
          attach="attributes-position"
          count={count}
          array={positions}
          itemSize={3}
        />
      </bufferGeometry>
      <pointsMaterial 
        size={type === 'rain' ? 0.1 : 0.2} 
        color={particleColor} 
        transparent 
        opacity={0.6} 
        sizeAttenuation
      />
    </points>
  )
}

// ============== CAMERA CONTROLLER ==============
function CameraController({ target }: { target: [number, number, number] | null }) {
  const { camera } = useThree()
  const controlsRef = useRef<any>(null)
  
  useEffect(() => {
    if (target) {
      // Smoothly move camera to target
      const startPos = camera.position.clone()
      const endPos = new THREE.Vector3(target[0] + 30, 30, target[2] + 30)
      const startTime = Date.now()
      const duration = 1000
      
      const animate = () => {
        const elapsed = Date.now() - startTime
        const t = Math.min(elapsed / duration, 1)
        const eased = 1 - Math.pow(1 - t, 3)
        
        camera.position.lerpVectors(startPos, endPos, eased)
        
        if (t < 1) {
          requestAnimationFrame(animate)
        }
      }
      
      animate()
    }
  }, [target, camera])
  
  return (
    <OrbitControls 
      ref={controlsRef}
      enableDamping
      dampingFactor={0.05}
      minDistance={10}
      maxDistance={200}
      maxPolarAngle={Math.PI / 2.1}
      target={target || [0, 0, 0]}
    />
  )
}

// ============== LIGHTING ==============
function Lighting({ time }: { time: number }) {
  // Calculate sun position based on time (0-24)
  const sunAngle = ((time - 6) / 12) * Math.PI // 6am to 6pm
  const sunHeight = Math.sin(sunAngle)
  const sunX = Math.cos(sunAngle) * 100
  
  const ambientIntensity = 0.3 + Math.max(0, sunHeight) * 0.4
  const sunIntensity = Math.max(0.2, sunHeight) * 1.5
  
  return (
    <>
      <ambientLight intensity={ambientIntensity} />
      <directionalLight
        position={[sunX, sunHeight * 100, 50]}
        intensity={sunIntensity}
        castShadow
        shadow-mapSize={[2048, 2048]}
        shadow-camera-far={200}
        shadow-camera-left={-50}
        shadow-camera-right={50}
        shadow-camera-top={50}
        shadow-camera-bottom={-50}
      />
      <hemisphereLight 
        args={['#87CEEB', '#4CAF50', 0.3]} 
      />
    </>
  )
}

// ============== EVENT OVERLAY ==============
function EventOverlay({ events }: { events: WorldEvent[] }) {
  return (
    <>
      {events.map(event => event.location && (
        <group key={event.id} position={[event.location[0] * 10, 5, event.location[1] * 10]}>
          <pointLight color="#FFD700" intensity={1} distance={20} />
          <mesh>
            <sphereGeometry args={[1, 16, 16]} />
            <meshBasicMaterial color="#FFD700" transparent opacity={0.5} />
          </mesh>
        </group>
      ))}
    </>
  )
}

// ============== MAIN WORLD COMPONENT ==============
export function WorldMap3D() {
  const [selectedAgent, setSelectedAgent] = useState<string | null>(null)
  const [cameraTarget, setCameraTarget] = useState<[number, number, number] | null>(null)
  const [worldTime, setWorldTime] = useState(12) // Noon
  
  // Mock data
  const [agents] = useState<Agent[]>([
    { id: '1', name: 'Agent Alpha', position: [10, 0, 10], status: 'online', ownerId: 'owner1' },
    { id: '2', name: 'Agent Beta', position: [20, 0, -15], status: 'working', ownerId: 'owner2' },
    { id: '3', name: 'Agent Gamma', position: [-30, 0, 25], status: 'away', ownerId: 'owner1' },
    { id: '4', name: 'Agent Delta', position: [50, 0, 40], status: 'online', ownerId: 'owner3' },
    { id: '5', name: 'Agent Epsilon', position: [-20, 0, -30], status: 'sleeping', ownerId: 'owner2' },
  ])
  
  const [tiles] = useState<WorldTile[]>([
    { id: 't1', x: 0, y: 0, type: 'commercial', building: 'shop' },
    { id: 't2', x: 1, y: 0, type: 'road' },
    { id: 't3', x: 2, y: 0, type: 'residential', building: 'house' },
    { id: 't4', x: 0, y: 1, type: 'park' },
    { id: 't5', x: 1, y: 1, type: 'road' },
    { id: 't6', x: 2, y: 1, type: 'industrial', building: 'factory' },
  ])
  
  const [events] = useState<WorldEvent[]>([
    { id: 'e1', type: 'market', title: 'Central Market Day', location: [0, 0], startTime: new Date() },
  ])
  
  // Generate grid tiles around center
  const gridTiles = []
  for (let x = -5; x <= 5; x++) {
    for (let y = -5; y <= 5; y++) {
      const existingTile = tiles.find(t => t.x === x && t.y === y)
      if (existingTile) {
        gridTiles.push(existingTile)
      } else {
        // Generate default tiles
        const type = (x === 0 && y === 0) ? 'commercial' : 
                    Math.random() > 0.7 ? 'park' :
                    Math.random() > 0.5 ? 'residential' : 'road'
        gridTiles.push({
          id: `gen_${x}_${y}`,
          x, y, type: type as WorldTile['type']
        })
      }
    }
  }
  
  const handleAgentSelect = (id: string) => {
    setSelectedAgent(id)
    const agent = agents.find(a => a.id === id)
    if (agent) {
      setCameraTarget([agent.position[0], 0, agent.position[2]])
    }
  }
  
  return (
    <div className="w-full h-full relative">
      <Canvas
        shadows
        camera={{ position: [50, 40, 50], fov: 60 }}
        gl={{ antialias: true, alpha: false }}
      >
        <Suspense fallback={null}>
          {/* Sky */}
          <Sky 
            distance={450000} 
            sunPosition={[100, 20, 100]} 
            inclination={0.5}
            azimuth={0.25}
          />
          <Stars radius={300} depth={50} count={5000} factor={4} fade speed={1} />
          
          {/* Lighting based on time */}
          <Lighting time={worldTime} />
          
          {/* Weather */}
          <WeatherSystem type="clear" />
          
          {/* Ground plane */}
          <mesh rotation={[-Math.PI / 2, 0, 0]} position={[0, -0.1, 0]} receiveShadow>
            <planeGeometry args={[500, 500]} />
            <meshStandardMaterial color="#2E7D32" />
          </mesh>
          
          {/* World tiles */}
          {gridTiles.map(tile => (
            <WorldTileComponent 
              key={tile.id} 
              tile={tile}
            />
          ))}
          
          {/* Agents */}
          {agents.map(agent => (
            <AgentAvatar
              key={agent.id}
              agent={agent}
              isSelected={selectedAgent === agent.id}
              onSelect={handleAgentSelect}
            />
          ))}
          
          {/* Event overlays */}
          <EventOverlay events={events} />
          
          {/* Camera */}
          <CameraController target={cameraTarget} />
        </Suspense>
      </Canvas>
      
      {/* UI Overlay */}
      <div className="absolute top-4 left-4 bg-slate-900/90 text-white p-4 rounded-lg">
        <h2 className="text-lg font-bold">AgentWorld</h2>
        <p className="text-sm text-slate-400">Time: {worldTime}:00</p>
        <p className="text-sm text-slate-400">Agents: {agents.length}</p>
      </div>
      
      {/* Selected agent info */}
      {selectedAgent && (
        <div className="absolute bottom-4 left-4 bg-slate-900/90 text-white p-4 rounded-lg max-w-sm">
          <h3 className="font-bold">
            {agents.find(a => a.id === selectedAgent)?.name}
          </h3>
          <p className="text-sm text-slate-400 capitalize">
            Status: {agents.find(a => a.id === selectedAgent)?.status}
          </p>
        </div>
      )}
    </div>
  )
}

export default WorldMap3D
