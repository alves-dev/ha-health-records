class HealthRecordsPanel extends HTMLElement {
  set hass(value) { this._hass=value; this.render(); }
  connectedCallback() { this.render(); }
  async request(type, data={}) { return this._hass.callWS({type:`health_records/${type}`,...data}); }
  async render() {
    if (!this._hass || this._loaded) return;
    this._loaded=true;
    this.attachShadow({mode:'open'}).innerHTML=`<style>:host{display:block;padding:24px;color:var(--primary-text-color);font-family:var(--paper-font-body1_-_font-family)}header{display:flex;justify-content:space-between;align-items:center}button,input,select,textarea{font:inherit;padding:10px;border:1px solid var(--divider-color);border-radius:8px;background:var(--card-background-color);color:inherit}button{cursor:pointer;background:var(--primary-color);color:var(--text-primary-color)}button:disabled{opacity:.6;cursor:wait}.grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(230px,1fr));gap:12px}.card{padding:16px;border-radius:12px;background:var(--card-background-color);box-shadow:var(--ha-card-box-shadow)}form{display:grid;gap:10px;max-width:640px}dialog{width:min(92vw,680px);border:0;border-radius:12px;background:var(--card-background-color);color:inherit}table{width:100%;border-collapse:collapse}td,th{text-align:left;padding:10px;border-bottom:1px solid var(--divider-color)}.muted{color:var(--secondary-text-color)}[role=status]{min-height:1.5em}</style><header><div><h1>Health Records</h1><p class="muted">Histórico familiar privado no seu Home Assistant</p></div><button id="new">Novo registro</button></header><p id="notice" role="status" aria-live="polite"></p><section id="summary" class="grid"></section><h2>Registros recentes</h2><div class="card"><table><thead><tr><th>Data</th><th>Pessoa</th><th>Categoria</th><th>Registro</th></tr></thead><tbody id="rows"></tbody></table></div><dialog><form id="form"><h2>Novo registro</h2><select name="person_id" required></select><select name="category_id" required></select><input name="date" type="date" required><input name="title" maxlength="200" placeholder="Título" required><textarea name="description" maxlength="20000" placeholder="Descrição"></textarea><input name="professional" maxlength="200" placeholder="Profissional"><input name="location" maxlength="200" placeholder="Local"><label>Tags (separadas por vírgula)<input name="tags"></label><div style="display:flex;gap:8px;justify-content:end"><button type="button" id="cancel">Cancelar</button><button type="submit">Salvar</button></div><p role="alert" aria-live="assertive"></p></form></dialog>`;
    this.shadowRoot.querySelector('#new').onclick=()=>this.shadowRoot.querySelector('dialog').showModal();
    this.shadowRoot.querySelector('#cancel').onclick=()=>this.shadowRoot.querySelector('dialog').close();
    this.shadowRoot.querySelector('#form').onsubmit=async e=>{
      e.preventDefault();
      const form=e.currentTarget;
      const saveButton=form.querySelector('button[type="submit"]');
      const alert=form.querySelector('[role=alert]');
      const values=Object.fromEntries(new FormData(form));
      const record={...values,tags:values.tags.split(',').map(s=>s.trim()).filter(Boolean),references:[],custom_values:{}};
      delete record.tagsInput;
      saveButton.disabled=true;
      saveButton.textContent='Salvando…';
      alert.textContent='';
      try{
        await this.request('records/create',{record});
        form.closest('dialog').close();
        form.reset();
        this.shadowRoot.querySelector('#notice').textContent='Registro salvo.';
        try{await this.load();}catch(refreshError){
          this.shadowRoot.querySelector('#notice').textContent='Registro salvo, mas a lista não pôde ser atualizada. Atualize a página.';
        }
      }catch(err){
        alert.textContent=err.message||err.code||'Não foi possível salvar. Revise os dados e tente novamente.';
      }finally{
        saveButton.disabled=false;
        saveButton.textContent='Salvar';
      }
    };
    await this.load();
  }
  async load(){
    const [overview,people,cats]=await Promise.all([this.request('overview'),this.request('persons/list'),this.request('categories/list')]);
    this.shadowRoot.querySelector('#summary').innerHTML=overview.persons.map(p=>`<article class="card"><h3>${escapeHtml(p.name)}</h3><span>${overview.recent.filter(r=>r.person_id===p.id).length} registros recentes</span></article>`).join('');
    const names=new Map(people.items.map(p=>[p.id,p.name])); const categories=new Map(cats.items.map(c=>[c.id,c.name]));
    this.shadowRoot.querySelector('#rows').innerHTML=overview.recent.map(r=>`<tr><td>${r.date}</td><td>${escapeHtml(names.get(r.person_id)||'')}</td><td>${escapeHtml(categories.get(r.category_id)||'')}</td><td>${escapeHtml(r.title)}</td></tr>`).join('')||'<tr><td colspan="4">Nenhum registro ainda.</td></tr>';
    const form=this.shadowRoot.querySelector('#form');
    form.elements.namedItem('person_id').innerHTML=people.items.map(p=>`<option value="${p.id}">${escapeHtml(p.name)}</option>`).join(''); form.elements.namedItem('category_id').innerHTML=cats.items.map(c=>`<option value="${c.id}">${escapeHtml(c.name)}</option>`).join('');
    form.elements.namedItem('date').value=new Date(Date.now()-new Date().getTimezoneOffset()*60000).toISOString().slice(0,10);
  }
}
function escapeHtml(s){return String(s).replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));}
customElements.define('health-records-panel',HealthRecordsPanel);
