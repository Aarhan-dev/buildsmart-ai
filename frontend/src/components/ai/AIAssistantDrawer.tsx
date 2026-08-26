import React, { useState } from 'react';
import { useBuilderData } from '../../context/BuilderDataContext';
import { Sparkles, X, Send, Bot, User, CheckCircle2 } from 'lucide-react';
import { formatINR } from '../../utils/formatters';

interface AIAssistantDrawerProps {
  isOpen: boolean;
  onClose: () => void;
}

export const AIAssistantDrawer: React.FC<AIAssistantDrawerProps> = ({ isOpen, onClose }) => {
  const { company, selectedProject, projects, metrics, towers, units, customers, materials, tasks, expenses } = useBuilderData();
  const [input, setInput] = useState('');
  const [messages, setMessages] = useState<Array<{ sender: 'user' | 'ai'; text: string }>>([
    {
      sender: 'ai',
      text: `Hello! I am your BuildSmart AI Assistant. Ask me anything about your construction progress, flat sales inventory, budget burn rate, or workforce attendance.`
    }
  ]);

  if (!isOpen) return null;

  const handleSend = (e: React.FormEvent) => {
    e.preventDefault();
    if (!input.trim()) return;

    const userText = input.trim();
    setInput('');
    setMessages(prev => [...prev, { sender: 'user', text: userText }]);

    // Database grounded answer generator based on live builder data
    setTimeout(() => {
      let reply = '';
      const q = userText.toLowerCase();

      if (q.includes('project') || q.includes('status')) {
        reply = `You have ${projects.length} registered project(s). Currently viewing **${selectedProject?.name || 'All Projects'}** with budget of ${formatINR(metrics.totalBudget)}. Overall construction progress is at **${metrics.overallProgressPct}%**.`;
      } else if (q.includes('flat') || q.includes('unit') || q.includes('inventory') || q.includes('available')) {
        reply = `**Inventory Breakdown**: Total Units: **${metrics.totalUnits}**, Available: **${metrics.availableUnits}**, Booked: **${metrics.bookedUnits}**, Sold: **${metrics.soldUnits}**. Total locked agreement value is **${formatINR(metrics.agreementValue)}**.`;
      } else if (q.includes('sale') || q.includes('collect') || q.includes('outstanding') || q.includes('due') || q.includes('money')) {
        reply = `**Sales & Collections**: Total Agreement Value: **${formatINR(metrics.agreementValue)}**, Amount Collected to date: **${formatINR(metrics.collectedAmount)}**, Remaining Outstanding Balance: **${formatINR(metrics.outstandingAmount)}**.`;
      } else if (q.includes('budget') || q.includes('expense') || q.includes('spent')) {
        reply = `**Financial Overview**: Allocated Baseline Budget: **${formatINR(metrics.totalBudget)}**, Total Expenses Recorded: **${formatINR(metrics.totalSpent)}**, Remaining Unspent Balance: **${formatINR(metrics.remainingBudget)}**.`;
      } else if (q.includes('worker') || q.includes('labour') || q.includes('manpower')) {
        reply = `**Workforce**: There are **${metrics.activeWorkersCount} workers currently present on site** out of ${metrics.totalWorkersCount} total registered workers.`;
      } else if (q.includes('material') || q.includes('stock') || q.includes('cement')) {
        const low = materials.filter(m => m.current_stock < m.min_stock_level);
        reply = `**Material Stock**: Tracking ${materials.length} raw materials. ${low.length > 0 ? `⚠️ **${low.length} material(s) below minimum buffer threshold**: ${low.map(m => m.name).join(', ')}.` : '✅ All stock levels are within safe operating buffers.'}`;
      } else {
        reply = `For **${selectedProject?.name || 'your projects'}**: We have ${metrics.totalUnits} flats (${metrics.availableUnits} available), ${formatINR(metrics.totalSpent)} expenses recorded against ${formatINR(metrics.totalBudget)} budget, and ${metrics.activeWorkersCount} active workers on site.`;
      }

      setMessages(prev => [...prev, { sender: 'ai', text: reply }]);
    }, 300);
  };

  return (
    <div className="fixed inset-y-0 right-0 z-50 w-full sm:w-96 bg-slate-950 border-l border-slate-800 shadow-2xl flex flex-col justify-between animate-in slide-in-from-right duration-200">
      {/* Header */}
      <div className="p-4 border-b border-slate-800 flex items-center justify-between bg-slate-900/50">
        <div className="flex items-center gap-2">
          <div className="flex h-8 w-8 items-center justify-center rounded-lg bg-amber-500 text-slate-950 font-bold">
            <Sparkles className="h-4 w-4" />
          </div>
          <div>
            <h3 className="font-bold text-white text-sm">BuildSmart AI Assistant</h3>
            <p className="text-[10px] text-emerald-400 flex items-center gap-1">
              <span className="h-1.5 w-1.5 rounded-full bg-emerald-500 animate-pulse" /> Live Grounded Data
            </p>
          </div>
        </div>
        <button onClick={onClose} className="p-1 text-slate-500 hover:text-white"><X className="h-5 w-5" /></button>
      </div>

      {/* Message Chat Body */}
      <div className="flex-1 overflow-y-auto p-4 space-y-4 text-xs">
        {messages.map((msg, idx) => (
          <div key={idx} className={`flex gap-2.5 ${msg.sender === 'user' ? 'justify-end' : 'justify-start'}`}>
            {msg.sender === 'ai' && (
              <div className="h-6 w-6 rounded-lg bg-amber-500/10 text-amber-400 flex items-center justify-center shrink-0">
                <Bot className="h-3.5 w-3.5" />
              </div>
            )}
            <div className={`p-3 rounded-2xl max-w-[85%] leading-relaxed ${
              msg.sender === 'user' ? 'bg-amber-500 text-slate-950 font-medium' : 'bg-slate-900 border border-slate-800 text-slate-200'
            }`}>
              {msg.text}
            </div>
          </div>
        ))}
      </div>

      {/* Input Box */}
      <form onSubmit={handleSend} className="p-3 border-t border-slate-800 bg-slate-900/50 flex gap-2">
        <input
          type="text"
          value={input}
          onChange={e => setInput(e.target.value)}
          placeholder="Ask: 'How many flats available?', 'Sales collections'..."
          className="flex-1 rounded-xl bg-slate-950 border border-slate-800 px-3 py-2 text-xs text-slate-100 placeholder-slate-500 focus:border-amber-500 focus:outline-none"
        />
        <button
          type="submit"
          className="p-2 rounded-xl bg-amber-500 text-slate-950 font-bold hover:brightness-110 shrink-0"
        >
          <Send className="h-4 w-4" />
        </button>
      </form>
    </div>
  );
};
