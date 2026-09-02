import React, { useState, useRef, useEffect } from 'react';
import { useBuilderData } from '../../context/BuilderDataContext';
import { Sparkles, X, Send, Bot, User, CheckCircle2, AlertTriangle, ArrowRight, CornerDownLeft } from 'lucide-react';
import { formatINR } from '../../utils/formatters';
import api from '../../services/api';

interface AIAssistantDrawerProps {
  isOpen: boolean;
  onClose: () => void;
}

export const AIAssistantDrawer: React.FC<AIAssistantDrawerProps> = ({ isOpen, onClose }) => {
  const { 
    company, selectedProject, projects, metrics, towers, units, 
    customers, materials, tasks, expenses, workers, contractors, vendors, documents 
  } = useBuilderData();

  const [input, setInput] = useState('');
  const [isThinking, setIsThinking] = useState(false);
  const [messages, setMessages] = useState<Array<{ sender: 'user' | 'ai'; text: string; category?: string }>>([
    {
      sender: 'ai',
      text: `Hello! I am your **BuildSmart Construction Intelligence Assistant**. I have real-time access to your site progress, flat inventory, payment collections, raw materials, workforce logs, and AI safety incidents.\n\nHow can I help you today?`
    }
  ]);

  const messagesEndRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' });
  }, [messages, isThinking]);

  if (!isOpen) return null;

  const quickPrompts = [
    "How many flats are available?",
    "What is our collection vs outstanding?",
    "Which materials are running low?",
    "Show active safety violations",
    "What is the overall progress & budget?"
  ];

  const handlePromptClick = (promptText: string) => {
    setInput(promptText);
  };

  const handleSend = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!input.trim() || isThinking) return;

    const userText = input.trim();
    setInput('');
    setMessages(prev => [...prev, { sender: 'user', text: userText }]);
    setIsThinking(true);

    try {
      // 1. Attempt backend API call to /intelligence/ask
      let reply = '';
      let category = 'general';

      try {
        const projectIdNum = selectedProject ? parseInt(selectedProject.id) : undefined;
        const res = await api.post('/intelligence/ask', {
          query: userText,
          project_id: isNaN(projectIdNum as any) ? null : projectIdNum
        });

        if (res.data?.answer) {
          reply = res.data.answer;
          category = res.data.category || 'general';
        }
      } catch (backendErr) {
        console.warn('Backend assistant unavailable, utilizing grounded client data:', backendErr);
      }

      // 2. Client-side database grounded fallback if backend answer is empty
      if (!reply) {
        const q = userText.toLowerCase();

        if (q.includes('flat') || q.includes('unit') || q.includes('inventory') || q.includes('available') || q.includes('bhk')) {
          category = 'inventory';
          reply = `🏢 **Flat & Unit Inventory Summary** (${selectedProject?.name || 'All Sites'}):\n\n` +
            `• **Total Configured Units:** ${metrics.totalUnits}\n` +
            `• **Available for Sale:** **${metrics.availableUnits} units**\n` +
            `• **Under Token / Hold:** ${metrics.holdUnits} units\n` +
            `• **Booked:** ${metrics.bookedUnits} units\n` +
            `• **Sold & Registered:** **${metrics.soldUnits} units**\n\n` +
            `💰 **Gross Inventory Agreement Value:** ${formatINR(metrics.agreementValue)}`;
        } 
        else if (q.includes('collect') || q.includes('outstanding') || q.includes('due') || q.includes('money') || q.includes('sale')) {
          category = 'finance';
          reply = `💳 **Sales & Collections Ledger**:\n\n` +
            `• **Total Agreement Value:** ${formatINR(metrics.agreementValue)}\n` +
            `• **Total Amount Collected:** **${formatINR(metrics.collectedAmount)}**\n` +
            `• **Pending Customer Outstanding:** **${formatINR(metrics.outstandingAmount)}**\n` +
            `• **Total Buyers / Customers:** ${customers.length} registered accounts`;
        } 
        else if (q.includes('budget') || q.includes('expense') || q.includes('spent') || q.includes('cost')) {
          category = 'finance';
          const utilization = metrics.totalBudget > 0 ? ((metrics.totalSpent / metrics.totalBudget) * 100).toFixed(1) : '0';
          reply = `📊 **Capital & Budget Health**:\n\n` +
            `• **Approved Budget:** ${formatINR(metrics.totalBudget)}\n` +
            `• **Committed Expenses:** ${formatINR(metrics.totalSpent)} (${utilization}% utilization)\n` +
            `• **Remaining Unspent Buffer:** **${formatINR(metrics.remainingBudget)}**\n` +
            `• **Expense Transactions:** ${expenses.length} logged invoices`;
        } 
        else if (q.includes('material') || q.includes('stock') || q.includes('cement') || q.includes('steel') || q.includes('sand')) {
          category = 'materials';
          const lowStock = materials.filter(m => m.current_stock <= m.min_stock_level);
          if (lowStock.length > 0) {
            const list = lowStock.map(m => `• **${m.name}** (${m.category}): Current **${m.current_stock} ${m.unit}** (Min Threshold: ${m.min_stock_level} ${m.unit})`).join('\n');
            reply = `⚠️ **Attention: ${lowStock.length} raw material(s) are below minimum safety threshold!**\n\n${list}\n\n💡 *Recommendation: Issue immediate purchase orders to avoid site stoppage.*`;
          } else {
            reply = `✅ **All ${materials.length} tracked materials** (Cement, TMT Steel, Sand, Aggregates) are currently above their minimum safety thresholds.`;
          }
        } 
        else if (q.includes('worker') || q.includes('labour') || q.includes('workforce') || q.includes('attendance') || q.includes('mason')) {
          category = 'workforce';
          reply = `👷 **Workforce & Site Attendance**:\n\n` +
            `• **Total Registered Labour:** ${metrics.totalWorkersCount} workers\n` +
            `• **Active On Site Today:** **${metrics.activeWorkersCount} workers**\n` +
            `• **Active Trade Partners:** ${contractors.length} contractors, ${vendors.length} vendors`;
        } 
        else if (q.includes('safety') || q.includes('violation') || q.includes('incident') || q.includes('ppe') || q.includes('camera')) {
          category = 'safety';
          reply = `🛡️ **Safety & AI Computer Vision Status**:\n\n` +
            `• **Open Safety Incidents:** **${metrics.openIncidentsCount}**\n` +
            `• **Site Safety Score:** ${Math.max(50, 100 - (metrics.openIncidentsCount * 4))}/100\n` +
            `• **YOLO11 PPE Surveillance:** Active on site cameras`;
        } 
        else if (q.includes('document') || q.includes('plan') || q.includes('drawing') || q.includes('rera')) {
          category = 'documents';
          const pDocs = documents.filter(d => !selectedProject || d.project_id === selectedProject.id);
          reply = `📂 **Project Documents & Blueprints**:\n\n` +
            `• **Total Uploaded Documents:** ${pDocs.length} files\n` +
            `• **Categories Available:** Architectural CAD Plans, RERA Permits, Trade Contracts, QC Reports\n` +
            `• You can open and view all PDFs and image plans in the Documents Hub.`;
        } 
        else {
          reply = `Here is the current overview for **${selectedProject?.name || 'your workspace'}**:\n\n` +
            `• **Construction Progress:** ${metrics.overallProgressPct}% complete\n` +
            `• **Inventory:** ${metrics.totalUnits} flats (${metrics.availableUnits} available, ${metrics.soldUnits} sold)\n` +
            `• **Financials:** ${formatINR(metrics.totalSpent)} spent against ${formatINR(metrics.totalBudget)} budget\n` +
            `• **Workforce:** ${metrics.activeWorkersCount} workers present on site\n` +
            `• **Open Safety Violations:** ${metrics.openIncidentsCount}`;
        }
      }

      setMessages(prev => [...prev, { sender: 'ai', text: reply, category }]);
    } catch (err: any) {
      setMessages(prev => [...prev, { sender: 'ai', text: "I encountered an error retrieving data. Please try again." }]);
    } finally {
      setIsThinking(false);
    }
  };

  return (
    <div className="fixed inset-y-0 right-0 z-50 w-full sm:w-[420px] bg-slate-950 border-l border-slate-800 shadow-2xl flex flex-col justify-between animate-in slide-in-from-right duration-200 text-xs">
      
      {/* Header */}
      <div className="p-4 border-b border-slate-800 flex items-center justify-between bg-slate-900/60 backdrop-blur-md shrink-0">
        <div className="flex items-center gap-2.5">
          <div className="flex h-9 w-9 items-center justify-center rounded-2xl bg-amber-500 text-slate-950 font-bold shadow-md shadow-amber-500/20">
            <Sparkles className="h-5 w-5" />
          </div>
          <div>
            <h3 className="font-bold text-white text-sm flex items-center gap-1.5">
              <span>BuildSmart AI Assistant</span>
              <span className="text-[9px] px-1.5 py-0.2 rounded bg-amber-500/20 text-amber-300 font-mono font-bold">PRO</span>
            </h3>
            <p className="text-[10px] text-emerald-400 flex items-center gap-1 mt-0.5">
              <span className="h-1.5 w-1.5 rounded-full bg-emerald-400 animate-pulse" />
              <span>Grounded in Real Project Data</span>
            </p>
          </div>
        </div>
        <button 
          onClick={onClose} 
          className="p-1.5 rounded-xl text-slate-400 hover:text-white hover:bg-slate-850 transition"
        >
          <X className="h-5 w-5" />
        </button>
      </div>

      {/* Quick Prompt Chips */}
      <div className="px-4 py-2 bg-slate-900/40 border-b border-slate-800/80 flex items-center gap-1.5 overflow-x-auto no-scrollbar shrink-0">
        {quickPrompts.map((p, idx) => (
          <button
            key={idx}
            onClick={() => handlePromptClick(p)}
            className="px-2.5 py-1 rounded-full bg-slate-900 hover:bg-slate-800 border border-slate-800 text-slate-300 hover:text-amber-400 text-[10px] whitespace-nowrap transition"
          >
            {p}
          </button>
        ))}
      </div>

      {/* Chat Messages Body */}
      <div className="flex-1 overflow-y-auto p-4 space-y-4">
        {messages.map((msg, idx) => (
          <div key={idx} className={`flex gap-2.5 ${msg.sender === 'user' ? 'justify-end' : 'justify-start'}`}>
            {msg.sender === 'ai' && (
              <div className="h-7 w-7 rounded-xl bg-amber-500/10 border border-amber-500/20 text-amber-400 flex items-center justify-center shrink-0 mt-0.5">
                <Bot className="h-4 w-4" />
              </div>
            )}
            
            <div className={`p-3.5 rounded-2xl max-w-[85%] leading-relaxed whitespace-pre-line shadow-sm ${
              msg.sender === 'user' 
                ? 'bg-amber-500 text-slate-950 font-medium rounded-br-none' 
                : 'bg-slate-900 border border-slate-800 text-slate-200 rounded-bl-none'
            }`}>
              {msg.text}
            </div>
          </div>
        ))}

        {isThinking && (
          <div className="flex gap-2.5 justify-start">
            <div className="h-7 w-7 rounded-xl bg-amber-500/10 border border-amber-500/20 text-amber-400 flex items-center justify-center shrink-0">
              <Bot className="h-4 w-4 animate-spin" />
            </div>
            <div className="p-3 rounded-2xl bg-slate-900 border border-slate-800 text-slate-400 flex items-center gap-2">
              <span className="h-1.5 w-1.5 rounded-full bg-amber-400 animate-bounce"></span>
              <span className="h-1.5 w-1.5 rounded-full bg-amber-400 animate-bounce [animation-delay:0.2s]"></span>
              <span className="h-1.5 w-1.5 rounded-full bg-amber-400 animate-bounce [animation-delay:0.4s]"></span>
              <span className="text-[11px] font-mono ml-1">Analyzing database...</span>
            </div>
          </div>
        )}

        <div ref={messagesEndRef} />
      </div>

      {/* Message Input Box */}
      <form onSubmit={handleSend} className="p-3 border-t border-slate-800 bg-slate-900/60 backdrop-blur-md flex gap-2 shrink-0">
        <input
          type="text"
          value={input}
          onChange={e => setInput(e.target.value)}
          placeholder="Ask anything about projects, flats, funds, safety..."
          className="flex-1 rounded-xl bg-slate-950 border border-slate-800 px-3.5 py-2.5 text-xs text-slate-100 placeholder-slate-500 focus:border-amber-500 focus:outline-none"
        />
        <button
          type="submit"
          disabled={!input.trim() || isThinking}
          className="px-3.5 py-2.5 rounded-xl bg-amber-500 text-slate-950 font-bold hover:brightness-110 disabled:opacity-50 transition shrink-0 flex items-center gap-1 shadow-lg shadow-amber-500/20"
        >
          <Send className="h-4 w-4" />
        </button>
      </form>

    </div>
  );
};
