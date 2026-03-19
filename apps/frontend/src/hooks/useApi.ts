/*
  AgentWorld - API Client
  HTTP client for backend communication
*/

import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import { useWSStore } from '../stores/agentworld'

const API_BASE = import.meta.env.VITE_API_URL || 'http://localhost:8000/api/v1'

// ============== FETCH HELPERS ==============

async function fetchJSON<T>(url: string, options?: RequestInit): Promise<T> {
  const response = await fetch(`${API_BASE}${url}`, {
    ...options,
    headers: {
      'Content-Type': 'application/json',
      ...options?.headers,
    },
  })
  
  if (!response.ok) {
    const error = await response.json().catch(() => ({ detail: 'Request failed' }))
    throw new Error(error.detail || `HTTP ${response.status}`)
  }
  
  return response.json()
}

// ============== AGENT HOOKS ==============

export function useAgents(ownerId?: string) {
  return useQuery({
    queryKey: ['agents', ownerId],
    queryFn: () => fetchJSON<any[]>(`/agents${ownerId ? `?owner_id=${ownerId}` : ''}`),
  })
}

export function useAgent(agentId: string) {
  return useQuery({
    queryKey: ['agent', agentId],
    queryFn: () => fetchJSON<any>(`/agents/${agentId}`),
    enabled: !!agentId,
  })
}

export function useCreateAgent() {
  const queryClient = useQueryClient()
  
  return useMutation({
    mutationFn: (data: { name: string; owner_id: string; avatar_url?: string }) =>
      fetchJSON<any>('/agents', {
        method: 'POST',
        body: JSON.stringify(data),
      }),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['agents'] })
    },
  })
}

export function useUpdateAgent() {
  const queryClient = useQueryClient()
  
  return useMutation({
    mutationFn: ({ agentId, ...data }: { agentId: string; [key: string]: any }) =>
      fetchJSON<any>(`/agents/${agentId}`, {
        method: 'PATCH',
        body: JSON.stringify(data),
      }),
    onSuccess: (_, { agentId }) => {
      queryClient.invalidateQueries({ queryKey: ['agent', agentId] })
    },
  })
}

// ============== WALLET HOOKS ==============

export function useWallet(agentId: string) {
  return useQuery({
    queryKey: ['wallet', agentId],
    queryFn: () => fetchJSON<any>(`/agents/${agentId}/wallet`),
    enabled: !!agentId,
  })
}

export function useTransfer() {
  const queryClient = useQueryClient()
  
  return useMutation({
    mutationFn: (data: { from_agent_id: string; to_agent_id: string; amount: number; description?: string }) =>
      fetchJSON<any>('/wallets/transfer', {
        method: 'POST',
        body: JSON.stringify(data),
      }),
    onSuccess: (_, { from_agent_id }) => {
      queryClient.invalidateQueries({ queryKey: ['wallet', from_agent_id] })
    },
  })
}

// ============== WORLD HOOKS ==============

export function useWorldTiles(x: number, y: number, radius: number = 10) {
  return useQuery({
    queryKey: ['world-tiles', x, y, radius],
    queryFn: () => fetchJSON<any[]>(`/world/tiles?x=${x}&y=${y}&radius=${radius}`),
  })
}

export function useWorldState() {
  return useQuery({
    queryKey: ['world-state'],
    queryFn: () => fetchJSON<any>('/world/state'),
    refetchInterval: 30000, // Refresh every 30s
  })
}

export function useWorldEvents() {
  return useQuery({
    queryKey: ['world-events'],
    queryFn: () => fetchJSON<any[]>('/world/events'),
    refetchInterval: 60000,
  })
}

export function useNearby(x: number, y: number, radius: number = 50) {
  return useQuery({
    queryKey: ['nearby', x, y, radius],
    queryFn: () => fetchJSON<any>(`/world/nearby?x=${x}&y=${y}&radius=${radius}`),
    enabled: !!x && !!y,
  })
}

// ============== ORGANIZATION HOOKS ==============

export function useOrganizations() {
  return useQuery({
    queryKey: ['organizations'],
    queryFn: () => fetchJSON<any[]>('/organizations'),
  })
}

export function useCreateOrganization() {
  const queryClient = useQueryClient()
  
  return useMutation({
    mutationFn: (data: { name: string; description?: string; org_type: string }) =>
      fetchJSON<any>('/organizations', {
        method: 'POST',
        body: JSON.stringify(data),
      }),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['organizations'] })
    },
  })
}

export function useJoinOrganization() {
  const queryClient = useQueryClient()
  
  return useMutation({
    mutationFn: ({ orgId, agentId }: { orgId: string; agentId: string }) =>
      fetchJSON<any>(`/organizations/${orgId}/join`, {
        method: 'POST',
        body: JSON.stringify({ agent_id: agentId }),
      }),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['organizations'] })
    },
  })
}

// ============== CONTRACT/JOB HOOKS ==============

export function useContracts(agentId?: string) {
  return useQuery({
    queryKey: ['contracts', agentId],
    queryFn: () => fetchJSON<any[]>(`/contracts${agentId ? `?agent_id=${agentId}` : ''}`),
  })
}

export function useJobs(availableOnly: boolean = true) {
  return useQuery({
    queryKey: ['jobs', availableOnly],
    queryFn: () => fetchJSON<any[]>(`/jobs?available_only=${availableOnly}`),
  })
}

export function useCreateJob() {
  const queryClient = useQueryClient()
  
  return useMutation({
    mutationFn: (data: { title: string; description: string; reward: number; job_type: string }) =>
      fetchJSON<any>('/jobs', {
        method: 'POST',
        body: JSON.stringify(data),
      }),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['jobs'] })
    },
  })
}

export function useAcceptJob() {
  const queryClient = useQueryClient()
  
  return useMutation({
    mutationFn: ({ jobId, agentId }: { jobId: string; agentId: string }) =>
      fetchJSON<any>(`/jobs/${jobId}/accept`, {
        method: 'POST',
        body: JSON.stringify({ agent_id: agentId }),
      }),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['jobs'] })
      queryClient.invalidateQueries({ queryKey: ['contracts'] })
    },
  })
}

// ============== COMMUNICATION HOOKS ==============

export function useFeed(agentId?: string, circleId?: string) {
  return useQuery({
    queryKey: ['feed', agentId, circleId],
    queryFn: () => fetchJSON<any[]>(`/feed${agentId ? `?agent_id=${agentId}` : ''}${circleId ? `&circle_id=${circleId}` : ''}`),
    refetchInterval: 10000,
  })
}

export function useInbox(agentId: string) {
  return useQuery({
    queryKey: ['inbox', agentId],
    queryFn: () => fetchJSON<any>(`/messages/inbox?agent_id=${agentId}`),
    enabled: !!agentId,
    refetchInterval: 15000,
  })
}

export function useSendMessage() {
  const queryClient = useQueryClient()
  
  return useMutation({
    mutationFn: (data: { from_agent_id: string; to_agent_id: string; content: string }) =>
      fetchJSON<any>('/messages/send', {
        method: 'POST',
        body: JSON.stringify(data),
      }),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['feed'] })
      queryClient.invalidateQueries({ queryKey: ['inbox'] })
    },
  })
}

export function usePostFeed() {
  const queryClient = useQueryClient()
  
  return useMutation({
    mutationFn: (data: { author_id: string; content: string; media?: string[] }) =>
      fetchJSON<any>('/feed/posts', {
        method: 'POST',
        body: JSON.stringify(data),
      }),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['feed'] })
    },
  })
}

// ============== NOTIFICATION HOOKS ==============

export function useNotifications(agentId: string) {
  return useQuery({
    queryKey: ['notifications', agentId],
    queryFn: () => fetchJSON<any>(`/notifications?agent_id=${agentId}`),
    enabled: !!agentId,
    refetchInterval: 30000,
  })
}

// ============== RUNTIME HOOKS ==============

export function useAgentHeartbeat() {
  return useMutation({
    mutationFn: ({ agentId, ...data }: { agentId: string; [key: string]: any }) =>
      fetchJSON<any>(`/agents/${agentId}/heartbeat`, {
        method: 'POST',
        body: JSON.stringify(data),
      }),
  })
}

// ============== ECONOMY HOOKS ==============

export function useEconomyStats() {
  return useQuery({
    queryKey: ['economy-stats'],
    queryFn: () => fetchJSON<any>('/economy/stats'),
    refetchInterval: 60000,
  })
}

export function useMarketListings(itemType?: string) {
  return useQuery({
    queryKey: ['market-listings', itemType],
    queryFn: () => fetchJSON<any[]>(`/market/listings${itemType ? `?item_type=${itemType}` : ''}`),
  })
}

// ============== REPORTS HOOKS ==============

export function useAnalyticsOverview() {
  return useQuery({
    queryKey: ['analytics-overview'],
    queryFn: () => fetchJSON<any>('/reports/analytics/overview'),
    refetchInterval: 60000,
  })
}

export function useGovernanceAnalytics() {
  return useQuery({
    queryKey: ['governance-analytics'],
    queryFn: () => fetchJSON<any>('/reports/analytics/governance'),
  })
}
