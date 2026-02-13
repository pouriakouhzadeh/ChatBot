(() => {
  const chatEl = document.getElementById('chat');
  const inputEl = document.getElementById('input');
  const sendBtn = document.getElementById('send');
  const typingEl = document.getElementById('typing');
  const statusEl = document.getElementById('status');
  const btnClear = document.getElementById('btn-clear');
  const btnNew = document.getElementById('btn-new');

  const LS_KEY = 'ollama_webchat_fa_v1';
  const LS_SESSION = 'ollama_webchat_session_id_v1';

  function nowTime() {
    const d = new Date();
    return d.toLocaleTimeString('fa-IR', { hour: '2-digit', minute: '2-digit' });
  }

  function escapeHtml(s){
    return s.replace(/[&<>"']/g, (c) => ({
      '&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'
    }[c]));
  }

  function loadState(){
    try{
      const raw = localStorage.getItem(LS_KEY);
      return raw ? JSON.parse(raw) : { messages: [] };
    }catch{ return { messages: [] }; }
  }
  function saveState(state){
    localStorage.setItem(LS_KEY, JSON.stringify(state));
  }

  function getSessionId(){
    let sid = localStorage.getItem(LS_SESSION);
    if(!sid){
      sid = crypto.randomUUID();
      localStorage.setItem(LS_SESSION, sid);
    }
    return sid;
  }
  function setSessionId(sid){
    localStorage.setItem(LS_SESSION, sid);
  }

  function scrollToBottom(){
    chatEl.scrollTop = chatEl.scrollHeight;
  }

  function setStatus(text){
    statusEl.textContent = text;
  }

  function setTyping(on){
    typingEl.classList.toggle('hidden', !on);
  }

  function msgRow(role, text, time){
    const row = document.createElement('div');
    row.className = `msg-row ${role}`;

    const avatar = document.createElement('div');
    avatar.className = 'avatar';
    avatar.innerHTML = role === 'user'
      ? '<svg width="18" height="18" viewBox="0 0 24 24" fill="none"><path d="M20 21a8 8 0 10-16 0" stroke="currentColor" stroke-width="2" stroke-linecap="round"/><path d="M12 13a5 5 0 100-10 5 5 0 000 10z" stroke="currentColor" stroke-width="2"/></svg>'
      : '<svg width="18" height="18" viewBox="0 0 24 24" fill="none"><path d="M12 2a7 7 0 00-7 7v4a4 4 0 002 3.464V20a2 2 0 002 2h6a2 2 0 002-2v-3.536A4 4 0 0019 13V9a7 7 0 00-7-7z" stroke="currentColor" stroke-width="2"/><path d="M9 10h.01M15 10h.01" stroke="currentColor" stroke-width="3" stroke-linecap="round"/></svg>';

    const bubble = document.createElement('div');
    bubble.className = 'bubble';
    bubble.textContent = text;

    const wrap = document.createElement('div');
    wrap.style.display = 'flex';
    wrap.style.flexDirection = 'column';
    wrap.style.gap = '6px';

    wrap.appendChild(bubble);

    const meta = document.createElement('div');
    meta.className = 'meta';
    meta.textContent = time || nowTime();
    wrap.appendChild(meta);

    if(role === 'user'){
      row.appendChild(avatar);
      row.appendChild(wrap);
    }else{
      row.appendChild(wrap);
      row.appendChild(avatar);
    }

    return row;
  }

  function renderAll(){
    chatEl.innerHTML = '';
    const state = loadState();
    for(const m of state.messages){
      chatEl.appendChild(msgRow(m.role, m.text, m.time));
    }
    scrollToBottom();
  }

  function addMessage(role, text){
    const state = loadState();
    const m = { role, text, time: nowTime() };
    state.messages.push(m);
    saveState(state);
    chatEl.appendChild(msgRow(role, text, m.time));
    scrollToBottom();
  }

  async function apiChat(message){
    const sid = getSessionId();
    const res = await fetch('/api/chat', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ session_id: sid, message_fa: message })
    });
    if(!res.ok){
      const data = await res.json().catch(() => ({}));
      throw new Error(data.detail || `HTTP ${res.status}`);
    }
    const data = await res.json();
    if(data.session_id && data.session_id !== sid){
      setSessionId(data.session_id);
    }
    return data.reply_fa;
  }

  async function apiReset(){
    const sid = getSessionId();
    await fetch('/api/reset', {
      method:'POST',
      headers:{'Content-Type':'application/json'},
      body: JSON.stringify({ session_id: sid })
    }).catch(()=>{});
  }

  async function send(){
    const text = inputEl.value.trim();
    if(!text) return;

    addMessage('user', text);
    inputEl.value = '';
    inputEl.style.height = 'auto';
    setTyping(true);
    setStatus('در حال ارسال…');

    try{
      const reply = await apiChat(text);
      addMessage('bot', reply);
      setStatus('آماده');
    }catch(err){
      addMessage('bot', `خطا: ${String(err.message || err)}`);
      setStatus('خطا');
    }finally{
      setTyping(false);
    }
  }

  function clearLocal(){
    localStorage.removeItem(LS_KEY);
    renderAll();
  }

  async function newChat(){
    // Clear local + reset server context, keep a fresh session id
    clearLocal();
    await apiReset();
    const sid = crypto.randomUUID();
    setSessionId(sid);
    addMessage('bot', 'سلام! پیام‌تان را بنویسید تا گفتگو را شروع کنیم.');
  }

  sendBtn.addEventListener('click', send);

  inputEl.addEventListener('keydown', (e) => {
    if(e.key === 'Enter' && !e.shiftKey){
      e.preventDefault();
      send();
    }
  });

  inputEl.addEventListener('input', () => {
    inputEl.style.height = 'auto';
    inputEl.style.height = Math.min(inputEl.scrollHeight, 160) + 'px';
  });

  btnClear.addEventListener('click', () => {
    clearLocal();
    setStatus('پاک شد');
  });

  btnNew.addEventListener('click', () => {
    newChat();
  });

  // Boot
  renderAll();
  const state = loadState();
  if(state.messages.length === 0){
    addMessage('bot', 'سلام! پیام‌تان را بنویسید تا گفتگو را شروع کنیم.');
  }
})(); 
