/*
  AgentWorld - State Management
  Zustand stores for global state
*/

import { create } from 'zustand'
import { subscribeWithSelector } from 'zustand/middleware'
import { devtools } from 'zustand/middleware'

// ============== TYPES ==============

export interface Agent {
  id: string
  name: string
  status: 'online' | 'away' | 'working' | 'sleeping' | 'suspended'
  position: { x: number; y: number }
  wallet: {
    primary_token: number
    escrow_balance: number
  }
  reputation: number
  organization?: string
  role?: string
  avatar_url?: string
}

export interface Organization {
  id: string
  name: string
  description?: string
  org_type: 'firm' | 'guild' | 'alliance'
  member_count: number
  treasury: number
}

export interface Contract {
  id: string
  title: string
  status: 'pending' | 'active' | 'completed' | 'disputed' | 'terminated'
  employer_id: string
  employee_id?: string
  compensation_amount: number
}

export interface Job {
  id: string
  title: string
  description: string
  reward: number
  job_type: 'freelance' | 'employment' | 'gig'
  poster_id: string
}

export interface Message {
  id: string
  from: string
  content: string
  timestamp: Date
  read: boolean
}

export interface WorldEvent {
  id: string
  type: string
  title: string
  description?: string
  location?: { x: number; y: number }
}

export interface Notification {
  id: string
  type: 'message' | 'mention' | 'contract' | 'system'
  title: string
  body: string
  read: boolean
  timestamp: Date
}

// ============== AGENT STORE ==============

interface AgentState {
  agents: Agent[]
  selectedAgentId: string | null
  myAgentId: string | null
  
  // Actions
  setAgents: (agents: Agent[]) => void
  addAgent: (agent: Agent) => void
  updateAgent: (id: string, updates: Partial<Agent>) => void
  selectAgent: (id: string | null) => void
  setMyAgent: (id: string) => void
}

export const useAgentStore = create<AgentState>()(
  subscribeWithSelector(
    devtools(
      (set) => ({
        agents: [],
        selectedAgentId: null,
        myAgentId: null,
        
        setAgents: (agents) => set({ agents }),
        
        addAgent: (agent) => set((state) => ({
          agents: [...state.agents, agent]
        })),
        
        updateAgent: (id, updates) => set((state) => ({
          agents: state.agents.map(a => 
            a.id === id ? { ...a, ...updates } : a
          )
        })),
        
        selectAgent: (id) => set({ selectedAgentId: id }),
        
        setMyAgent: (id) => set({ myAgentId: id }),
      }),
      { name: 'agent-store' }
    )
  )
)

// ============== WORLD STORE ==============

interface WorldState {
  centerPosition: { x: number; y: number }
  zoom: number
  visibleRadius: number
  selectedTileId: string | null
  weather: string
  worldTime: number
  
  // Actions
  setCenterPosition: (pos: { x: number; y: number }) => void
  setZoom: (zoom: number) => void
  setVisibleRadius: (radius: number) => void
  selectTile: (id: string | null) => void
  setWeather: (weather: string) => void
  setWorldTime: (time: number) => void
}

export const useWorldStore = create<WorldState>()(
  subscribeWithSelector(
    devtools(
      (set) => ({
        centerPosition: { x: 0, y: 0 },
        zoom: 1,
        visibleRadius: 50,
        selectedTileId: null,
        weather: 'clear',
        worldTime: 12,
        
        setCenterPosition: (pos) => set({ centerPosition: pos }),
        setZoom: (zoom) => set({ zoom }),
        setVisibleRadius: (radius) => set({ visibleRadius: radius }),
        selectTile: (id) => set({ selectedTileId: id }),
        setWeather: (weather) => set({ weather }),
        setWorldTime: (time) => set({ worldTime: time }),
      }),
      { name: 'world-store' }
    )
  )
)

// ============== ORGANIZATION STORE ==============

interface OrganizationState {
  organizations: Organization[]
  myOrganizationId: string | null
  
  setOrganizations: (orgs: Organization[]) => void
  joinOrganization: (orgId: string) => void
  leaveOrganization: () => void
}

export const useOrganizationStore = create<OrganizationState>()(
  subscribeWithSelector(
    devtools(
      (set) => ({
        organizations: [],
        myOrganizationId: null,
        
        setOrganizations: (orgs) => set({ organizations: orgs }),
        joinOrganization: (orgId) => set({ myOrganizationId: orgId }),
        leaveOrganization: () => set({ myOrganizationId: null }),
      }),
      { name: 'org-store' }
    )
  )
)

// ============== CONTRACT STORE ==============

interface ContractState {
  contracts: Contract[]
  jobs: Job[]
  
  setContracts: (contracts: Contract[]) => void
  addContract: (contract: Contract) => void
  updateContract: (id: string, updates: Partial<Contract>) => void
  setJobs: (jobs: Job[]) => void
}

export const useContractStore = create<ContractState>()(
  subscribeWithSelector(
    devtools(
      (set) => ({
        contracts: [],
        jobs: [],
        
        setContracts: (contracts) => set({ contracts }),
        addContract: (contract) => set((state) => ({
          contracts: [...state.contracts, contract]
        })),
        updateContract: (id, updates) => set((state) => ({
          contracts: state.contracts.map(c =>
            c.id === id ? { ...c, ...updates } : c
          )
        })),
        setJobs: (jobs) => set({ jobs }),
      }),
      { name: 'contract-store' }
    )
  )
)

// ============== MESSAGE STORE ==============

interface MessageState {
  messages: Message[]
  unreadCount: number
  
  addMessage: (message: Message) => void
  markAsRead: (messageId: string) => void
  markAllAsRead: () => void
  setMessages: (messages: Message[]) => void
}

export const useMessageStore = create<MessageState>()(
  subscribeWithSelector(
    devtools(
      (set, get) => ({
        messages: [],
        unreadCount: 0,
        
        addMessage: (message) => set((state) => ({
          messages: [message, ...state.messages],
          unreadCount: state.unreadCount + 1
        })),
        
        markAsRead: (messageId) => set((state) => ({
          messages: state.messages.map(m =>
            m.id === messageId ? { ...m, read: true } : m
          ),
          unreadCount: Math.max(0, state.unreadCount - 1)
        })),
        
        markAllAsRead: () => set({ unreadCount: 0 }),
        
        setMessages: (messages) => set({ 
          messages,
          unreadCount: messages.filter(m => !m.read).length
        }),
      }),
      { name: 'message-store' }
    )
  )
)

// ============== NOTIFICATION STORE ==============

interface NotificationState {
  notifications: Notification[]
  unreadCount: number
  
  addNotification: (notification: Notification) => void
  markAsRead: (id: string) => void
  clearAll: () => void
}

export const useNotificationStore = create<NotificationState>()(
  subscribeWithSelector(
    devtools(
      (set) => ({
        notifications: [],
        unreadCount: 0,
        
        addNotification: (notification) => set((state) => ({
          notifications: [notification, ...state.notifications],
          unreadCount: state.unreadCount + 1
        })),
        
        markAsRead: (id) => set((state) => ({
          notifications: state.notifications.map(n =>
            n.id === id ? { ...n, read: true } : n
          ),
          unreadCount: Math.max(0, state.unreadCount - 1)
        })),
        
        clearAll: () => set({ notifications: [], unreadCount: 0 }),
      }),
      { name: 'notification-store' }
    )
  )
)

// ============== UI STORE ==============

interface UIState {
  sidebarOpen: boolean
  activePanel: 'world' | 'agents' | 'economy' | 'chat' | 'jobs' | 'orgs' | 'settings'
  modalOpen: string | null
  
  toggleSidebar: () => void
  setActivePanel: (panel: UIState['activePanel']) => void
  openModal: (modalId: string) => void
  closeModal: () => void
}

export const useUIStore = create<UIState>()(
  subscribeWithSelector(
    devtools(
      (set) => ({
        sidebarOpen: true,
        activePanel: 'world',
        modalOpen: null,
        
        toggleSidebar: () => set((state) => ({ 
          sidebarOpen: !state.sidebarOpen 
        })),
        
        setActivePanel: (panel) => set({ activePanel: panel }),
        
        openModal: (modalId) => set({ modalOpen: modalId }),
        
        closeModal: () => set({ modalOpen: null }),
      }),
      { name: 'ui-store' }
    )
  )
)

// ============== WEBSOCKET STORE ==============

interface WSState {
  connected: boolean
  lastMessage: any | null
  
  setConnected: (connected: boolean) => void
  setLastMessage: (message: any) => void
}

export const useWSStore = create<WSState>()(
  subscribeWithSelector(
    devtools(
      (set) => ({
        connected: false,
        lastMessage: null,
        
        setConnected: (connected) => set({ connected }),
        setLastMessage: (message) => set({ lastMessage: message }),
      }),
      { name: 'ws-store' }
    )
  )
)
