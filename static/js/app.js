/**
 * Claude Advisory Demo — Frontend Logic
 * Handles: chat flow, SSE streaming, model selector, cost tracking, markdown rendering
 */

/* =====================================================================
   State
===================================================================== */
const state = {
  mode: 'strategic-brief',
  streaming: false,
  totalCost: 0,
  totalInputTokens: 0,
  totalOutputTokens: 0,
  callCount: 0,
};

/* =====================================================================
   DOM refs
===================================================================== */
const $ = (id) => document.getElementById(id);

const els = {
  modeSelector:      $('modeSelector'),
  messageInput:      $('messageInput'),
  sendBtn:           $('sendBtn'),
  resetBtn:          $('resetBtn'),
  messageThread:     $('messageThread'),
  welcomeState:      $('welcomeState'),
  typingIndicator:   $('typingIndicator'),
  costDisplay:       $('costDisplay'),
  costBadge:         $('costBadge'),
  activityLog:       $('activityLog'),
  liveDot:           $('liveDot'),
  activeTierName:    $('activeTierName'),
  activeTierSub:     $('activeTierSub'),
  activeTierDesc:    $('activeTierDesc'),
  statCalls:         $('statCalls'),
  statInputTokens:   $('statInputTokens'),
  statOutputTokens:  $('statOutputTokens'),
  statCost:          $('statCost'),
  samplePrompts:     $('samplePrompts'),
};

/* =====================================================================
   Tier metadata (mirrors the server config)
===================================================================== */
const TIERS = {
  'dual-model':       { label: 'Dual-Model',       sub: 'Haiku + Opus', desc: 'Smart routing — triage then depth',    modelLabel: 'Haiku→Opus' },
  'strategic-brief':  { label: 'Strategic Brief',  sub: 'Sonnet Solo',  desc: 'Balanced depth and clarity',           modelLabel: 'Sonnet 4.6' },
  'quick-insight':    { label: 'Quick Insight',    sub: 'Haiku Solo',   desc: 'Rapid answers, concise guidance',       modelLabel: 'Haiku 4.5'  },
  'expert-analysis':  { label: 'Expert Analysis',  sub: 'Opus Solo',    desc: 'Deep strategic frameworks',            modelLabel: 'Opus 4.6'   },
};

/* =====================================================================
   Minimal Markdown → HTML renderer
===================================================================== */
function renderMarkdown(text) {
  // Escape HTML first (except we'll re-add intentional tags)
  const esc = (s) => s.replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;');

  // Code blocks (``` ... ```)
  text = text.replace(/```(\w*)\n?([\s\S]*?)```/g, (_, lang, code) =>
    `<pre><code class="lang-${lang || 'text'}">${esc(code.trim())}</code></pre>`
  );

  // Inline code
  text = text.replace(/`([^`]+)`/g, (_, code) => `<code>${esc(code)}</code>`);

  // Headers
  text = text.replace(/^### (.+)$/gm, '<h3>$1</h3>');
  text = text.replace(/^## (.+)$/gm,  '<h2>$1</h2>');
  text = text.replace(/^# (.+)$/gm,   '<h1>$1</h1>');

  // Horizontal rule
  text = text.replace(/^---+$/gm, '<hr/>');

  // Bold & italic
  text = text.replace(/\*\*\*(.+?)\*\*\*/g, '<strong><em>$1</em></strong>');
  text = text.replace(/\*\*(.+?)\*\*/g,     '<strong>$1</strong>');
  text = text.replace(/\*(.+?)\*/g,          '<em>$1</em>');

  // Numbered lists
  text = text.replace(/((?:^\d+\. .+\n?)+)/gm, (match) => {
    const items = match.trim().split('\n')
      .map(line => `<li>${line.replace(/^\d+\. /, '')}</li>`)
      .join('');
    return `<ol>${items}</ol>`;
  });

  // Bullet lists
  text = text.replace(/((?:^[-*•] .+\n?)+)/gm, (match) => {
    const items = match.trim().split('\n')
      .map(line => `<li>${line.replace(/^[-*•] /, '')}</li>`)
      .join('');
    return `<ul>${items}</ul>`;
  });

  // Paragraphs (double newline)
  text = text.replace(/\n{2,}/g, '</p><p>');
  text = `<p>${text}</p>`;

  // Single line breaks
  text = text.replace(/\n/g, '<br/>');

  // Clean up empty paragraphs
  text = text.replace(/<p><\/p>/g, '');
  text = text.replace(/<p>(<(?:h[1-3]|ul|ol|pre|hr)[^>]*>)/g, '$1');
  text = text.replace(/(<\/(?:h[1-3]|ul|ol|pre|hr)>)<\/p>/g, '$1');

  return text;
}

/* =====================================================================
   Mode (tier) selector
===================================================================== */
function setMode(modeKey) {
  state.mode = modeKey;

  // Update buttons
  els.modeSelector.querySelectorAll('.mode-btn').forEach(btn => {
    btn.classList.toggle('active', btn.dataset.mode === modeKey);
  });

  // Update active tier card
  const tier = TIERS[modeKey] || TIERS['strategic-brief'];
  els.activeTierName.textContent = tier.label;
  els.activeTierSub.textContent  = tier.sub;
  els.activeTierDesc.textContent = tier.desc;
}

els.modeSelector.addEventListener('click', (e) => {
  const btn = e.target.closest('.mode-btn');
  if (btn && !state.streaming) setMode(btn.dataset.mode);
});

/* =====================================================================
   Message rendering
===================================================================== */
function showThread() {
  els.welcomeState.style.display = 'none';
  els.messageThread.style.display = 'flex';
}

function formatTime() {
  return new Date().toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' });
}

function appendUserMessage(text) {
  showThread();
  const tpl  = document.getElementById('userMessageTpl').content.cloneNode(true);
  const node = tpl.querySelector('.message');
  node.querySelector('.message-bubble').textContent = text;
  els.messageThread.appendChild(node);
  scrollToBottom();
  return node;
}

function appendAssistantMessage(modelLabel) {
  showThread();
  const tpl  = document.getElementById('assistantMessageTpl').content.cloneNode(true);
  const node = tpl.querySelector('.message');
  node.querySelector('.message-model').textContent = modelLabel || 'Claude Advisory';
  node.querySelector('.message-time').textContent  = formatTime();
  const bubble = node.querySelector('.message-bubble');
  bubble.classList.add('streaming-cursor');
  els.messageThread.appendChild(node);
  scrollToBottom();
  return { node, bubble };
}

function finaliseAssistantBubble(bubble, html) {
  bubble.classList.remove('streaming-cursor');
  bubble.innerHTML = html;
}

function scrollToBottom() {
  els.messageThread.scrollTop = els.messageThread.scrollHeight;
}

/* =====================================================================
   Activity panel
===================================================================== */
function setLive(active) {
  els.liveDot.classList.toggle('active', active);
}

function addActivityEntry({ modelLabel, inputTokens, outputTokens, cost, routerUsed, routerInfo }) {
  // Remove empty placeholder
  const empty = els.activityLog.querySelector('.activity-empty');
  if (empty) empty.remove();

  const tpl   = document.getElementById('activityEntryTpl').content.cloneNode(true);
  const entry = tpl.querySelector('.activity-entry');

  entry.querySelector('.activity-model-badge').textContent = modelLabel;
  entry.querySelector('.activity-time').textContent        = formatTime();
  entry.querySelector('.activity-entry-tokens').textContent =
    `↑ ${inputTokens.toLocaleString()} in · ↓ ${outputTokens.toLocaleString()} out · $${cost.toFixed(4)}`;

  if (routerUsed && routerInfo) {
    const routerEl = entry.querySelector('.activity-entry-router');
    routerEl.style.display = '';
    routerEl.textContent   = `⚡ Routed via Haiku → ${routerInfo}`;
  }

  // Prepend so newest is at top
  els.activityLog.insertBefore(entry, els.activityLog.firstChild);
}

function updateStats() {
  els.statCalls.textContent        = state.callCount;
  els.statInputTokens.textContent  = state.totalInputTokens.toLocaleString();
  els.statOutputTokens.textContent = state.totalOutputTokens.toLocaleString();
  const cost = `$${state.totalCost.toFixed(4)}`;
  els.statCost.textContent    = cost;
  els.costDisplay.textContent = cost;

  // Flash the cost badge
  els.costBadge.classList.add('flash');
  setTimeout(() => els.costBadge.classList.remove('flash'), 600);
}

/* =====================================================================
   Core chat function
===================================================================== */
async function sendMessage(text) {
  if (!text.trim() || state.streaming) return;

  state.streaming = true;
  els.sendBtn.disabled    = true;
  els.messageInput.value  = '';
  els.messageInput.style.height = '';

  appendUserMessage(text);

  // Show typing indicator
  els.typingIndicator.style.display = 'flex';
  setLive(true);
  scrollToBottom();

  let assistantNode   = null;
  let assistantBubble = null;
  let fullText        = '';
  let modelLabel      = TIERS[state.mode]?.modelLabel || 'Claude';
  let activityData    = null;
  let routerDecision  = null;

  try {
    const response = await fetch('/chat', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ message: text, mode: state.mode }),
    });

    if (!response.ok) throw new Error(`HTTP ${response.status}`);

    const reader = response.body.getReader();
    const decoder = new TextDecoder();
    let buffer = '';

    while (true) {
      const { done, value } = await reader.read();
      if (done) break;

      buffer += decoder.decode(value, { stream: true });
      const parts = buffer.split('\n\n');
      buffer = parts.pop(); // incomplete chunk

      for (const part of parts) {
        if (!part.startsWith('data: ')) continue;
        const raw = part.slice(6).trim();
        if (!raw) continue;

        let payload;
        try { payload = JSON.parse(raw); } catch { continue; }

        if (payload.type === 'router_decision') {
          routerDecision = payload;
        }

        if (payload.type === 'activity') {
          activityData = payload;
          // Determine display model label
          if (payload.router_used) {
            modelLabel = `Haiku→Opus`;
          } else {
            // Infer friendly name from model id
            const m = payload.primary_model || '';
            if (m.includes('haiku'))  modelLabel = 'Haiku 4.5';
            else if (m.includes('sonnet')) modelLabel = 'Sonnet 4.6';
            else if (m.includes('opus'))   modelLabel = 'Opus 4.6';
          }

          // Hide typing, show message bubble
          els.typingIndicator.style.display = 'none';
          const res = appendAssistantMessage(modelLabel);
          assistantNode   = res.node;
          assistantBubble = res.bubble;
        }

        if (payload.type === 'delta' && assistantBubble) {
          fullText += payload.text;
          // Show raw text while streaming (fast), convert to markdown at end
          assistantBubble.textContent = fullText;
          scrollToBottom();
        }

        if (payload.type === 'done') {
          const { input_tokens, output_tokens, cost } = payload;

          // Render final markdown
          if (assistantBubble) {
            finaliseAssistantBubble(assistantBubble, renderMarkdown(payload.full_text || fullText));
            scrollToBottom();
          }

          // Update state
          state.totalCost         += cost;
          state.totalInputTokens  += input_tokens;
          state.totalOutputTokens += output_tokens;
          state.callCount         += 1;
          updateStats();

          // Add activity log entry
          addActivityEntry({
            modelLabel,
            inputTokens:  input_tokens,
            outputTokens: output_tokens,
            cost,
            routerUsed:   activityData?.router_used || false,
            routerInfo:   routerDecision ? `${routerDecision.complexity} → Opus` : null,
          });
        }
      }
    }
  } catch (err) {
    els.typingIndicator.style.display = 'none';
    console.error('Chat error:', err);

    // Show error in thread
    showThread();
    const errDiv = document.createElement('div');
    errDiv.className = 'message message--assistant';
    errDiv.innerHTML = `
      <div class="message-avatar" style="background:#EF4444">!</div>
      <div class="message-content">
        <div class="message-bubble" style="border-color:#FCA5A5;background:#FEF2F2;color:#991B1B;">
          Connection error — please check your API key and try again.
        </div>
      </div>`;
    els.messageThread.appendChild(errDiv);
    scrollToBottom();
  } finally {
    state.streaming          = false;
    els.sendBtn.disabled     = false;
    els.typingIndicator.style.display = 'none';
    setLive(false);
  }
}

/* =====================================================================
   Input handling
===================================================================== */
els.messageInput.addEventListener('keydown', (e) => {
  if (e.key === 'Enter' && !e.shiftKey) {
    e.preventDefault();
    sendMessage(els.messageInput.value);
  }
});

els.sendBtn.addEventListener('click', () => {
  sendMessage(els.messageInput.value);
});

// Auto-resize textarea
els.messageInput.addEventListener('input', () => {
  els.messageInput.style.height = 'auto';
  els.messageInput.style.height = Math.min(els.messageInput.scrollHeight, 160) + 'px';
});

/* =====================================================================
   Sample prompts
===================================================================== */
if (els.samplePrompts) {
  els.samplePrompts.addEventListener('click', (e) => {
    const chip = e.target.closest('.prompt-chip');
    if (chip) {
      const prompt = chip.dataset.prompt;
      els.messageInput.value = prompt;
      els.messageInput.dispatchEvent(new Event('input'));
      sendMessage(prompt);
    }
  });
}

/* =====================================================================
   Reset session
===================================================================== */
els.resetBtn.addEventListener('click', async () => {
  if (state.streaming) return;

  await fetch('/reset', { method: 'POST' });

  // Reset UI
  els.messageThread.innerHTML = '';
  els.messageThread.style.display = 'none';
  els.welcomeState.style.display  = '';
  els.typingIndicator.style.display = 'none';

  // Reset stats
  state.totalCost         = 0;
  state.totalInputTokens  = 0;
  state.totalOutputTokens = 0;
  state.callCount         = 0;
  updateStats();

  // Clear activity log
  els.activityLog.innerHTML = '<div class="activity-empty">No calls yet in this session</div>';
  setLive(false);
});

/* =====================================================================
   Init
===================================================================== */
setMode('strategic-brief');
els.messageInput.focus();
