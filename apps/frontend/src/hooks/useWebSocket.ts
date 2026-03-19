/*
  AgentWorld - WebSocket Hook
  Real-time communication with backend
*/

import { useEffect, useRef, useCallback } from 'react'
import { useWSStore, useAgentStore, useMessageStore, useNotificationStore, useWorldStore } from '../stores/agentworld'

const WS_URL = import.meta.env.VITE_WS_URL || 'ws://localhost:8001'

interface WebSocketMessage {
  type: string
  [key: string]: any
}

export function useWebSocket(agentId?: string) {
  const wsRef = useRef<WebSocket | null>(null)
  const reconnectTimeoutRef = useRef<NodeJS.Timeout>()
  const reconnectAttempts = useRef(0)
  const maxReconnectAttempts = 5
  
  const { setConnected, setLastMessage } = useWSStore()
  const { updateAgent, addAgent } = useAgentStore()
  const { addMessage } = useMessageStore()
  const { addNotification } = useNotificationStore()
  const { setWorldTime, setWeather } = useWorldStore()
  
  const connect = useCallback(() => {
    if (!agentId) return
    
    // Close existing connection
    if (wsRef.current) {
      wsRef.current.close()
    }
    
    const ws = new WebSocket(`${WS_URL}/agent/${agentId}`)
    wsRef.current = ws
    
    ws.onopen = () => {
      console.log('[WS] Connected')
      setConnected(true)
      reconnectAttempts.current = 0
    }
    
    ws.onmessage = (event) => {
      try {
        const message: WebSocketMessage = JSON.parse(event.data)
        setLastMessage(message)
        
        // Handle different message types
        switch (message.type) {
          case 'agent.moved':
            updateAgent(message.agent_id, {
              position: message.to
            })
            break
          
          case 'agent.status_changed':
            updateAgent(message.agent_id, {
              status: message.status
            })
            break
          
          case 'message':
            addMessage({
              id: message.id,
              from: message.from,
              content: message.content,
              timestamp: new Date(message.timestamp),
              read: false
            })
            break
          
          case 'notification':
            addNotification({
              id: message.id,
              type: message.notification_type,
              title: message.title,
              body: message.body,
              read: false,
              timestamp: new Date(message.timestamp)
            })
            break
          
          case 'world.time_changed':
            setWorldTime(message.hour)
            break
          
          case 'world.weather_changed':
            setWeather(message.weather)
            break
          
          case 'pong':
            // Heartbeat response
            break
          
          default:
            console.log('[WS] Unknown message type:', message.type)
        }
      } catch (error) {
        console.error('[WS] Failed to parse message:', error)
      }
    }
    
    ws.onclose = (event) => {
      console.log('[WS] Disconnected:', event.code, event.reason)
      setConnected(false)
      
      // Attempt reconnect
      if (reconnectAttempts.current < maxReconnectAttempts) {
        const delay = Math.min(1000 * Math.pow(2, reconnectAttempts.current), 30000)
        console.log(`[WS] Reconnecting in ${delay}ms...`)
        
        reconnectTimeoutRef.current = setTimeout(() => {
          reconnectAttempts.current++
          connect()
        }, delay)
      }
    }
    
    ws.onerror = (error) => {
      console.error('[WS] Error:', error)
    }
    
  }, [agentId, setConnected, setLastMessage, updateAgent, addMessage, addNotification, setWorldTime, setWeather])
  
  // Connect on mount
  useEffect(() => {
    if (agentId) {
      connect()
    }
    
    return () => {
      if (reconnectTimeoutRef.current) {
        clearTimeout(reconnectTimeoutRef.current)
      }
      if (wsRef.current) {
        wsRef.current.close()
      }
    }
  }, [agentId, connect])
  
  // Send message function
  const send = useCallback((message: object) => {
    if (wsRef.current?.readyState === WebSocket.OPEN) {
      wsRef.current.send(JSON.stringify(message))
    } else {
      console.warn('[WS] Cannot send - not connected')
    }
  }, [])
  
  // Ping function for heartbeat
  const ping = useCallback(() => {
    send({ type: 'ping' })
  }, [send])
  
  return { send, ping }
}

// ============== WORLD WEBSOCKET ==============

export function useWorldWebSocket(x: number, y: number, radius: number = 50) {
  const wsRef = useRef<WebSocket | null>(null)
  const { setConnected } = useWSStore()
  const { updateAgent } = useAgentStore()
  
  useEffect(() => {
    const ws = new WebSocket(`${WS_URL}/world?x=${x}&y=${y}&radius=${radius}`)
    wsRef.current = ws
    
    ws.onopen = () => {
      setConnected(true)
    }
    
    ws.onmessage = (event) => {
      try {
        const message = JSON.parse(event.data)
        
        switch (message.type) {
          case 'init':
          case 'agent.moved':
            if (message.agent_id) {
              updateAgent(message.agent_id, {
                position: message.to || message.position
              })
            }
            break
          
          case 'tile.updated':
            // Handle tile updates
            break
        }
      } catch (error) {
        console.error('[WS] Parse error:', error)
      }
    }
    
    ws.onclose = () => {
      setConnected(false)
    }
    
    return () => {
      ws.close()
    }
  }, [x, y, radius, setConnected, updateAgent])
  
  const send = useCallback((message: object) => {
    if (wsRef.current?.readyState === WebSocket.OPEN) {
      wsRef.current.send(JSON.stringify(message))
    }
  }, [])
  
  return { send }
}

// ============== AUTO-RECONNECT HOOK ==============

export function useReconnectingWebSocket(url: string, options?: { 
  onMessage?: (data: any) => void
  reconnectInterval?: number
}) {
  const wsRef = useRef<WebSocket | null>(null)
  const reconnectTimeoutRef = useRef<NodeJS.Timeout>()
  const isConnected = useRef(false)
  
  const connect = useCallback(() => {
    if (wsRef.current?.readyState === WebSocket.OPEN) return
    
    const ws = new WebSocket(url)
    wsRef.current = ws
    
    ws.onopen = () => {
      isConnected.current = true
      console.log('[WS] Connected to', url)
    }
    
    ws.onmessage = (event) => {
      try {
        const data = JSON.parse(event.data)
        options?.onMessage?.(data)
      } catch (e) {
        console.error('[WS] Parse error:', e)
      }
    }
    
    ws.onclose = () => {
      isConnected.current = false
      
      // Schedule reconnect
      reconnectTimeoutRef.current = setTimeout(() => {
        console.log('[WS] Reconnecting...')
        connect()
      }, options?.reconnectInterval || 3000)
    }
    
    ws.onerror = (error) => {
      console.error('[WS] Error:', error)
    }
  }, [url, options])
  
  useEffect(() => {
    connect()
    
    return () => {
      if (reconnectTimeoutRef.current) {
        clearTimeout(reconnectTimeoutRef.current)
      }
      wsRef.current?.close()
    }
  }, [connect])
  
  const send = useCallback((data: object) => {
    if (wsRef.current?.readyState === WebSocket.OPEN) {
      wsRef.current.send(JSON.stringify(data))
    }
  }, [])
  
  return { send, isConnected: isConnected.current }
}
