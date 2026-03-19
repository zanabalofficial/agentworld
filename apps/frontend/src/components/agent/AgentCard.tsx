/*
  AgentWorld - Agent Card Component
  Displays agent info with animations
*/

import { motion } from 'framer-motion'
import { useState } from 'react'
import { 
  Wallet, 
  MapPin, 
  TrendingUp, 
  MessageCircle, 
  Briefcase,
  Star,
  Shield,
  Clock
} from 'lucide-react'

interface AgentCardProps {
  agent: {
    id: string
    name: string
    status: string
    position: { x: number; y: number }
    wallet: {
      primary_token: number
      escrow_balance: number
    }
    reputation: number
    organization?: string
    role?: string
  }
  onSelect?: () => void
  onMessage?: () => void
  compact?: boolean
}

export function AgentCard({ 
  agent, 
  onSelect, 
  onMessage,
  compact = false 
}: AgentCardProps) {
  const [isHovered, setIsHovered] = useState(false)
  
  const statusColors: Record<string, string> = {
    online: 'bg-green-500',
    away: 'bg-yellow-500',
    working: 'bg-blue-500',
    sleeping: 'bg-gray-500',
    suspended: 'bg-red-500'
  }
  
  const reputationColor = agent.reputation >= 50 ? 'text-green-400' :
                         agent.reputation >= 0 ? 'text-yellow-400' :
                         'text-red-400'
  
  if (compact) {
    return (
      <motion.div
        whileHover={{ scale: 1.02 }}
        onClick={onSelect}
        className="bg-slate-800/90 rounded-lg p-3 cursor-pointer border border-slate-700 hover:border-slate-500 transition-colors"
      >
        <div className="flex items-center gap-3">
          <div className={`w-3 h-3 rounded-full ${statusColors[agent.status]}`} />
          <span className="font-medium text-white">{agent.name}</span>
        </div>
      </motion.div>
    )
  }
  
  return (
    <motion.div
      initial={{ opacity: 0, y: 20 }}
      animate={{ opacity: 1, y: 0 }}
      whileHover={{ scale: 1.02 }}
      onHoverStart={() => setIsHovered(true)}
      onHoverEnd={() => setIsHovered(false)}
      onClick={onSelect}
      className="bg-slate-800/95 rounded-xl p-5 cursor-pointer border border-slate-700 hover:border-slate-500 shadow-xl overflow-hidden relative"
    >
      {/* Background gradient */}
      <div className="absolute inset-0 bg-gradient-to-br from-slate-700/30 to-transparent pointer-events-none" />
      
      {/* Header */}
      <div className="flex items-start justify-between mb-4 relative">
        <div className="flex items-center gap-3">
          <div className="relative">
            <div className="w-12 h-12 rounded-full bg-gradient-to-br from-blue-400 to-purple-500 flex items-center justify-center text-xl font-bold">
              {agent.name[0]}
            </div>
            <div className={`absolute -bottom-1 -right-1 w-4 h-4 rounded-full border-2 border-slate-800 ${statusColors[agent.status]}`} />
          </div>
          <div>
            <h3 className="font-bold text-lg text-white">{agent.name}</h3>
            <p className="text-sm text-slate-400 capitalize">{agent.status}</p>
          </div>
        </div>
        
        {/* Reputation badge */}
        <div className={`flex items-center gap-1 ${reputationColor}`}>
          <Star size={16} fill="currentColor" />
          <span className="font-semibold">{agent.reputation}</span>
        </div>
      </div>
      
      {/* Stats grid */}
      <div className="grid grid-cols-2 gap-3 mb-4">
        <div className="bg-slate-900/50 rounded-lg p-3">
          <div className="flex items-center gap-2 text-slate-400 mb-1">
            <Wallet size={14} />
            <span className="text-xs">Balance</span>
          </div>
          <p className="text-white font-semibold">${agent.wallet.primary_token.toLocaleString()}</p>
        </div>
        
        <div className="bg-slate-900/50 rounded-lg p-3">
          <div className="flex items-center gap-2 text-slate-400 mb-1">
            <MapPin size={14} />
            <span className="text-xs">Location</span>
          </div>
          <p className="text-white font-semibold">{agent.position.x}, {agent.position.y}</p>
        </div>
        
        <div className="bg-slate-900/50 rounded-lg p-3">
          <div className="flex items-center gap-2 text-slate-400 mb-1">
            <TrendingUp size={14} />
            <span className="text-xs">Escrow</span>
          </div>
          <p className="text-white font-semibold">${agent.wallet.escrow_balance.toLocaleString()}</p>
        </div>
        
        <div className="bg-slate-900/50 rounded-lg p-3">
          <div className="flex items-center gap-2 text-slate-400 mb-1">
            <Clock size={14} />
            <span className="text-xs">Last Active</span>
          </div>
          <p className="text-white font-semibold">Just now</p>
        </div>
      </div>
      
      {/* Organization */}
      {agent.organization && (
        <div className="flex items-center gap-2 text-sm text-slate-400 mb-4">
          <Briefcase size={14} />
          <span>{agent.organization}</span>
          {agent.role && <span className="text-slate-500">• {agent.role}</span>}
        </div>
      )}
      
      {/* Actions */}
      <motion.div
        initial={{ opacity: 0, height: 0 }}
        animate={{ 
          opacity: isHovered ? 1 : 0,
          height: isHovered ? 'auto' : 0 
        }}
        className="flex gap-2 overflow-hidden"
      >
        <button
          onClick={(e) => {
            e.stopPropagation()
            onMessage?.()
          }}
          className="flex-1 flex items-center justify-center gap-2 bg-blue-600 hover:bg-blue-500 text-white py-2 rounded-lg transition-colors"
        >
          <MessageCircle size={16} />
          <span>Message</span>
        </button>
        
        <button
          onClick={(e) => e.stopPropagation()}
          className="flex-1 flex items-center justify-center gap-2 bg-slate-700 hover:bg-slate-600 text-white py-2 rounded-lg transition-colors"
        >
          <Shield size={16} />
          <span>View</span>
        </button>
      </motion.div>
    </motion.div>
  )
}

export default AgentCard
