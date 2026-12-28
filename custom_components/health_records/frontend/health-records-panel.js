const escapeHtml = (value) => String(value ?? "").replace(/[&<>"']/g, (character) => (
  {"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[character]
));
const ENGLISH = {
  "Histórico familiar": "Family history", "Seus registros de saúde em um só lugar": "Your health records in one place",
  "+ Novo registro": "+ New record", "Visão geral": "Overview", "Pessoas": "People", "Registros": "Records",
  "Categorias": "Categories", "Configurações": "Settings", "Registros recentes": "Recent records",
  "Data": "Date", "Pessoa": "Person", "Categoria": "Category", "Registro": "Record", "Ações": "Actions",
  "Carregar mais": "Load more", "Novo registro": "New record", "Editar registro": "Edit record",
  "Título": "Title", "Descrição": "Description", "Profissional": "Professional", "Local": "Location",
  "Tags, separadas por vírgula": "Tags, separated by commas", "Campos da categoria": "Category fields",
  "Links e documentos externos": "External links and documents", "+ Adicionar link": "+ Add link",
  "Cancelar": "Cancel", "Salvar": "Save", "Detalhes": "Details", "Editar": "Edit", "Excluir": "Delete",
  "Nome": "Name", "URL": "URL", "Remover": "Remove", "Total de registros": "Total records",
  "Registros recentes": "Recent records", "Nenhum registro ainda.": "No records yet.",
  "Pessoas e evolução": "People and trends", "Histórico da pessoa": "Person history",
  "Categorias e campos": "Categories and fields", "+ Nova categoria": "+ New category",
  "Renomear": "Rename", "Arquivar": "Archive", "Reativar": "Reactivate", "+ Campo": "+ Field",
  "Tags": "Tags", "Backup JSON": "JSON backup", "Exportar": "Export", "Validar e importar": "Validate and import",
  "Mesclar sem sobrescrever": "Merge without overwriting", "Substituir todos os dados": "Replace all data",
  "Importar arquivo JSON": "Import JSON file", "Não informado": "Not provided", "Sim": "Yes", "Não": "No",
  "A partir de": "From date", "Até": "To date", "Categorias e campos": "Categories and fields",
  "Organize categorias e defina os campos que aparecem ao criar ou editar um registro.": "Organize categories and define the fields shown when creating or editing a record.",
  "Campos personalizados": "Custom fields", "Nenhum campo cadastrado.": "No fields yet.",
  "campo": "field", "campos": "fields", "Arquivada": "Archived", "Arquivado": "Archived",
  "Geral": "General", "Obrigatório": "Required", "Gráfico": "Chart", "Nenhuma tag cadastrada.": "No tags yet.",
};

const describeFieldGroup = (groupName) => ({
  OD: "OD (olho direito)",
  OE: "OE (olho esquerdo)",
}[groupName] || groupName || "Geral");

const chartNumber = (value) => Number.isInteger(Number(value)) ? String(value) : Number(value).toFixed(2).replace(/0+$/, "").replace(/\.$/, "");

class HealthRecordsPanel extends HTMLElement {
  set hass(value) {
    this._hass = value;
    if (this.isConnected && !this._ready) this.start();
  }

  connectedCallback() {
    if (this._hass && !this._ready) this.start();
  }

  request(type, data = {}) {
    return this._hass.callWS({type: `health_records/${type}`, ...data});
  }

  async start() {
    this._ready = true;
    this.attachShadow({mode: "open"});
    this.shadowRoot.innerHTML = `
      <style>
        :host { display:block; min-height:100vh; padding:clamp(16px,3vw,36px); color:var(--primary-text-color,#202d3a); background:var(--primary-background-color,#f4f8fb); font-family:var(--paper-font-body1_-_font-family, sans-serif); box-sizing:border-box }
        * { box-sizing:border-box }
        .shell { max-width:1180px; margin:auto }
        .hero { display:flex; flex-wrap:wrap; align-items:center; justify-content:space-between; gap:20px; padding:28px; border-radius:22px; background:linear-gradient(125deg,var(--primary-color,#03a9f4),#116b91); color:white; box-shadow:0 12px 32px #0002 }
        .hero h1 { margin:4px 0 6px; font-size:clamp(27px,4vw,38px) }
        .hero p { margin:0; opacity:.9 }
        .eyebrow { font-size:12px; text-transform:uppercase; letter-spacing:.14em; font-weight:700 }
        button, input, select, textarea { font:inherit }
        button { cursor:pointer; border:0; border-radius:10px; padding:10px 16px; background:var(--primary-color,#03a9f4); color:var(--text-primary-color, white); font-weight:600 }
        button:hover { filter:brightness(.94) }
        button:disabled { opacity:.55; cursor:wait }
        .hero button { background:white; color:#116b91 }
        .secondary { background:transparent; color:var(--primary-text-color,#202d3a); border:1px solid var(--divider-color,#e2e8ee) }
        .danger { color:var(--error-color,#c62828); background:transparent; border:1px solid currentColor }
        .small { padding:7px 10px; font-size:13px }
        .cards { display:grid; grid-template-columns:repeat(auto-fit,minmax(180px,1fr)); gap:14px; margin:22px 0 30px }
        .card, .panel { background:var(--card-background-color,#fff); border:1px solid var(--divider-color,#e2e8ee); border-radius:16px; box-shadow:var(--ha-card-box-shadow) }
        .card { padding:18px }
        .card strong { display:block; font-size:28px; margin-top:10px }
        .muted { color:var(--secondary-text-color,#607080) }
        .section-head { display:flex; justify-content:space-between; align-items:center; flex-wrap:wrap; gap:12px; margin-bottom:14px }
        h2 { margin:0; font-size:22px }
        .filters { display:grid; grid-template-columns:minmax(180px,2fr) repeat(2,minmax(150px,1fr)); gap:10px; margin-bottom:14px }
        .date-filter { display:grid; gap:4px; color:var(--secondary-text-color,#607080); font-size:12px; font-weight:600 }
        .date-filter input { color:var(--primary-text-color,#202d3a); font-weight:400 }
        .section-error { margin:12px 0; padding:12px; border-radius:10px; color:var(--error-color,#c62828); background:var(--card-background-color,#fff); border:1px solid var(--error-color,#c62828) }
        .field-editor { display:grid; gap:10px; margin-top:16px; padding:16px; border:1px solid var(--divider-color,#e2e8ee); border-radius:12px }
        #category-cards { display:grid; grid-template-columns:repeat(auto-fit,minmax(min(100%, 480px),1fr)); gap:14px; margin:22px 0 30px; align-items:start }
        .category-card { min-width:0; padding:20px }
        .category-header, .category-field { display:flex; justify-content:space-between; align-items:flex-start; gap:14px; flex-wrap:wrap }
        .category-title { min-width:0; flex:1 1 180px; overflow-wrap:anywhere }
        .category-title h3 { margin:0 0 6px; font-size:18px }
        .category-title p { margin:0; font-size:13px }
        .category-card .actions { flex-wrap:wrap; justify-content:flex-start }
        .category-fields { margin-top:16px; border-top:1px solid var(--divider-color,#e2e8ee); padding-top:14px }
        .category-fields summary { cursor:pointer; font-weight:600; padding:4px 0 }
        .category-field { padding:12px 0; border-bottom:1px solid var(--divider-color,#e2e8ee) }
        .category-field-info { flex:1 1 140px; min-width:0; overflow-wrap:anywhere }
        .category-field-info strong { display:block; font-size:14px; margin:0 }
        .category-field-info .muted { display:block; font-size:12px; margin-top:4px }
        .category-field-actions { display:flex; flex-wrap:wrap; gap:6px }
        .category-add-field { margin-top:14px }
        .field-editor input[type=checkbox] { width:auto; min-height:0; margin-right:6px }
        input, select, textarea { width:100%; min-height:42px; padding:9px 12px; border:1px solid var(--divider-color,#e2e8ee); border-radius:10px; background:var(--card-background-color,#fff); color:var(--primary-text-color,#202d3a) }
        textarea { min-height:90px; resize:vertical }
        .panel { overflow:hidden }
        .table-wrap { overflow-x:auto }
        table { width:100%; border-collapse:collapse; min-width:650px }
        th, td { padding:14px 16px; text-align:left; border-bottom:1px solid var(--divider-color,#e2e8ee); vertical-align:middle }
        th { font-size:12px; text-transform:uppercase; letter-spacing:.07em; color:var(--secondary-text-color,#607080) }
        tr:last-child td { border-bottom:0 }
        .actions { display:flex; gap:8px; justify-content:flex-end }
        .empty { padding:34px; text-align:center; color:var(--secondary-text-color,#607080) }
        dialog { width:min(94vw,760px); max-height:90vh; border:0; border-radius:18px; padding:0; background:var(--card-background-color,#fff); color:var(--primary-text-color,#202d3a); box-shadow:0 22px 70px #0005 }
        dialog::backdrop { background:#071a2bb0 }
        form { padding:24px; overflow:auto; max-height:90vh }
        form h2 { margin-bottom:18px }
        .form-grid { display:grid; grid-template-columns:repeat(2,minmax(0,1fr)); gap:14px }
        label { display:block; font-size:13px; font-weight:600 }
        label input, label select, label textarea { margin-top:6px; font-weight:400 }
        .wide { grid-column:1/-1 }
        fieldset { border:1px solid var(--divider-color,#e2e8ee); border-radius:12px; margin:16px 0 0; padding:14px }
        #fields { display:grid; grid-template-columns:repeat(auto-fit,minmax(210px,1fr)); gap:14px }
        .field-group { display:grid; gap:10px; align-content:start }
        .field-group h3 { margin:0 0 4px; font-size:15px }
        legend { padding:0 6px; font-weight:700 }
        .reference { display:grid; grid-template-columns:1fr 2fr auto; gap:8px; margin-bottom:8px; align-items:end }
        .footer { display:flex; justify-content:flex-end; gap:10px; margin-top:22px }
        [role="alert"] { color:var(--error-color,#c62828) }
        #notice { min-height:24px; margin:12px 0 }
        @media(max-width:650px) { .filters,.form-grid { grid-template-columns:1fr } .reference { grid-template-columns:1fr } .hero { padding:22px } form { padding:18px } }
      </style>
      <div class="shell">
        <header class="hero"><div><span class="eyebrow">Histórico familiar</span><h1>Health Records</h1><p>Seus registros de saúde em um só lugar</p></div><button id="new">+ Novo registro</button></header>
        <p id="notice" role="status" aria-live="polite"></p>
        <section id="cards" class="cards" aria-label="Resumo"></section>
        <div class="section-head"><h2>Registros</h2><span id="count" class="muted"></span></div>
        <div class="filters"><input id="search" type="search" placeholder="Buscar registros" aria-label="Buscar registros"><select id="person-filter" aria-label="Filtrar por pessoa"></select><select id="category-filter" aria-label="Filtrar por categoria"></select><input id="tag-filter" placeholder="Tag" aria-label="Filtrar por tag"><label class="date-filter">A partir de<input id="from-filter" type="date" aria-label="Data inicial"></label><label class="date-filter">Até<input id="to-filter" type="date" aria-label="Data final"></label></div>
        <section class="panel"><div class="table-wrap"><table><thead><tr><th>Data</th><th>Pessoa</th><th>Categoria</th><th>Registro</th><th>Ações</th></tr></thead><tbody id="rows"></tbody></table></div><div id="empty" class="empty" hidden>Nenhum registro encontrado.</div></section>
        <div class="footer"><button id="more" class="secondary" hidden>Carregar mais</button></div>
      </div>
      <dialog id="editor"><form id="form"><h2 id="form-title">Novo registro</h2><div class="form-grid">
        <label>Pessoa<select name="person_id" required></select></label><label>Categoria<select name="category_id" required></select></label>
        <label>Data<input name="date" type="date" required></label><label>Título<input name="title" maxlength="200" required></label>
        <label class="wide">Descrição<textarea name="description" maxlength="20000"></textarea></label>
        <label>Profissional<input name="professional" maxlength="200"></label><label>Local<input name="location" maxlength="200"></label>
        <label class="wide">Tags, separadas por vírgula<input name="tags"></label>
      </div><fieldset id="custom-fields"><legend>Campos da categoria</legend><div id="fields"></div></fieldset>
      <fieldset><legend>Links e documentos externos</legend><div id="references"></div><button type="button" id="add-reference" class="secondary small">+ Adicionar link</button></fieldset>
      <p role="alert" aria-live="assertive"></p><div class="footer"><button type="button" id="cancel" class="secondary">Cancelar</button><button type="submit" id="save">Salvar</button></div></form></dialog>`;
    this.buildViews();
    this.shadowRoot.querySelector("#form").addEventListener("input", () => { this.dirty = true; });
    this.shadowRoot.querySelector("#form").addEventListener("change", () => { this.dirty = true; });
    this.shadowRoot.querySelector("#editor").addEventListener("cancel", (event) => {
      if (this.dirty && !window.confirm("Descartar alterações não salvas?")) event.preventDefault();
    });
    this.shadowRoot.querySelector("#new").onclick = () => this.openEditor();
    this.shadowRoot.querySelector("#cancel").onclick = () => this.closeEditor();
    this.shadowRoot.querySelector("#add-reference").onclick = () => this.addReference();
    this.shadowRoot.querySelector("#form").onsubmit = (event) => this.save(event);
    this.shadowRoot.querySelector('select[name="category_id"]').onchange = async () => {
      const save = this.shadowRoot.querySelector("#save");
      save.disabled = true;
      try {
        await this.loadFields();
        this.dirty = true;
      } catch (error) {
        this.shadowRoot.querySelector('#form [role="alert"]').textContent = error.message || "Não foi possível carregar os campos.";
      } finally {
        save.disabled = false;
      }
    };
    for (const id of ["search", "person-filter", "category-filter", "tag-filter", "from-filter", "to-filter"]) {
      this.shadowRoot.querySelector(`#${id}`).onchange = () => this.loadRecords();
    }
    this.shadowRoot.querySelector("#more").onclick = () => this.loadRecords(true);
    this.shadowRoot.querySelector("#rows").onclick = (event) => this.rowAction(event);
    try { await this.load(); } catch (error) { this.notice(error.message || "Não foi possível carregar os registros.", true); }
  }

  notice(message, error = false) {
    const element = this.shadowRoot.querySelector("#notice");
    element.textContent = message;
    element.style.color = error ? "var(--error-color,#c62828)" : "";
  }

  translateVisible() {
    if (this._hass.language?.toLowerCase().startsWith("pt")) return;
    const walker = document.createTreeWalker(this.shadowRoot, NodeFilter.SHOW_TEXT);
    while (walker.nextNode()) {
      const node = walker.currentNode;
      const value = node.textContent.trim();
      if (ENGLISH[value]) node.textContent = node.textContent.replace(value, ENGLISH[value]);
    }
    for (const element of this.shadowRoot.querySelectorAll("[placeholder],[aria-label]")) {
      for (const attribute of ["placeholder", "aria-label"]) {
        const value = element.getAttribute(attribute);
        if (ENGLISH[value]) element.setAttribute(attribute, ENGLISH[value]);
      }
    }
  }

  buildViews() {
    const shell = this.shadowRoot.querySelector(".shell");
    const nav = document.createElement("nav");
    nav.className = "section-head";
    nav.style.margin = "20px 0";
    nav.innerHTML = '<button data-view="overview">Visão geral</button><button data-view="people" class="secondary">Pessoas</button><button data-view="records" class="secondary">Registros</button><button data-view="categories" class="secondary">Categorias</button><button data-view="settings" class="secondary">Configurações</button>';
    this.shadowRoot.querySelector("#notice").after(nav);
    this.views = {};
    for (const name of ["overview", "people", "records", "categories", "settings"]) {
      const section = document.createElement("section");
      section.id = `view-${name}`;
      section.hidden = name !== "overview";
      shell.append(section);
      this.views[name] = section;
    }
    this.views.overview.append(this.shadowRoot.querySelector("#cards"));
    this.views.overview.insertAdjacentHTML("beforeend", '<h2 style="margin:24px 0 12px">Registros recentes</h2><div id="recent" class="cards"></div>');
    for (const selector of [".section-head:has(h2)", ".filters", ".panel", ".footer:has(#more)"]) {
      this.views.records.append(this.shadowRoot.querySelector(selector));
    }
    nav.onclick = (event) => {
      const button = event.target.closest("button[data-view]");
      if (button) this.showView(button.dataset.view);
    };
    this.translateVisible();
  }

  async showView(name) {
    for (const [key, section] of Object.entries(this.views)) section.hidden = key !== name;
    for (const button of this.shadowRoot.querySelectorAll("nav button")) button.classList.toggle("secondary", button.dataset.view !== name);
    try {
      if (name === "people") await this.loadPeopleView();
      if (name === "categories") await this.loadCategoriesView();
      if (name === "settings") this.loadSettingsView();
      if (name === "records") await this.loadRecords();
    } catch (error) { this.notice(error.message || "Não foi possível carregar esta seção.", true); }
  }

  async load() {
    const [people, categories] = await Promise.all([this.request("persons/list"), this.request("categories/list")]);
    this.people = people.items;
    this.categories = categories.items;
    const option = (item) => `<option value="${escapeHtml(item.id)}">${escapeHtml(item.name)}</option>`;
    this.shadowRoot.querySelector('#form select[name="person_id"]').innerHTML = this.people.map(option).join("");
    this.shadowRoot.querySelector('#form select[name="category_id"]').innerHTML = this.categories.map(option).join("");
    this.shadowRoot.querySelector("#person-filter").innerHTML = '<option value="">Todas as pessoas</option>' + this.people.map(option).join("");
    this.shadowRoot.querySelector("#category-filter").innerHTML = '<option value="">Todas as categorias</option>' + this.categories.map(option).join("");
    await this.loadRecords();
  }

  async loadRecords(append = false) {
    const offset = append ? (this.offset || 0) : 0;
    const result = await this.request("records/list", {
      offset, limit: 50,
      person_id: this.shadowRoot.querySelector("#person-filter").value,
      category_id: this.shadowRoot.querySelector("#category-filter").value,
      query: this.shadowRoot.querySelector("#search").value.trim(),
      tags: this.shadowRoot.querySelector("#tag-filter").value.trim() ? [this.shadowRoot.querySelector("#tag-filter").value.trim()] : [],
      from: this.shadowRoot.querySelector("#from-filter").value,
      to: this.shadowRoot.querySelector("#to-filter").value,
    });
    const rows = this.shadowRoot.querySelector("#rows");
    if (!append) rows.replaceChildren();
    const names = new Map(this.people.map((person) => [person.id, person.name]));
    const categories = new Map(this.categories.map((category) => [category.id, category.name]));
    for (const record of result.items) {
      const row = document.createElement("tr");
      row.innerHTML = `<td>${escapeHtml(record.date)}</td><td>${escapeHtml(names.get(record.person_id))}</td><td>${escapeHtml(categories.get(record.category_id))}</td><td><strong>${escapeHtml(record.title)}</strong></td><td><div class="actions"><button class="secondary small" data-action="details" data-id="${escapeHtml(record.id)}">Detalhes</button><button class="secondary small" data-action="edit" data-id="${escapeHtml(record.id)}">Editar</button><button class="danger small" data-action="delete" data-id="${escapeHtml(record.id)}">Excluir</button></div></td>`;
      rows.append(row);
    }
    this.offset = result.next_offset;
    this.shadowRoot.querySelector("#more").hidden = result.next_offset === null;
    this.shadowRoot.querySelector("#empty").hidden = rows.children.length > 0;
    this.shadowRoot.querySelector("#count").textContent = `${result.total} registro(s)`;
    if (!append) {
      this.shadowRoot.querySelector("#cards").innerHTML = `<div class="card"><span class="muted">Total de registros</span><strong>${result.total}</strong></div><div class="card"><span class="muted">Pessoas</span><strong>${this.people.length}</strong></div><div class="card"><span class="muted">Categorias</span><strong>${this.categories.length}</strong></div>`;
      this.shadowRoot.querySelector("#recent").innerHTML = result.items.slice(0, 5).map((r) => `<article class="card"><span class="muted">${escapeHtml(r.date)}</span><h3>${escapeHtml(r.title)}</h3><span>${escapeHtml(names.get(r.person_id))}</span></article>`).join("") || '<p class="muted">Nenhum registro ainda.</p>';
    }
    this.translateVisible();
  }

  async loadPeopleView() {
    const section = this.views.people;
    section.innerHTML = '<div class="section-head"><h2>Pessoas e evolução</h2></div><div class="filters"><select id="chart-person" aria-label="Pessoa"></select><select id="chart-category" aria-label="Categoria"></select><select id="chart-field" aria-label="Campo numérico"></select><input id="chart-from" type="date" aria-label="Data inicial"><input id="chart-to" type="date" aria-label="Data final"></div><div id="chart" class="card"></div><h2 style="margin:24px 0 12px">Histórico da pessoa</h2><div id="timeline" class="cards"></div>';
    const allPeople = await this.request("persons/list", {include_archived: true});
    section.querySelector("#chart-person").innerHTML = allPeople.items.map((p) => `<option value="${escapeHtml(p.id)}">${escapeHtml(p.name)}${p.archived ? " (arquivada)" : ""}</option>`).join("");
    section.querySelector("#chart-category").innerHTML = this.categories.map((c) => `<option value="${escapeHtml(c.id)}">${escapeHtml(c.name)}</option>`).join("");
    const updateFields = async () => {
      const category_id = section.querySelector("#chart-category").value;
      const fields = await this.request("fields/list", {category_id});
      section._chartFields = fields.items;
      section.querySelector("#chart-field").innerHTML = fields.items.filter((f) => f.chart_enabled).map((f) => {
        const group = describeFieldGroup(f.group_name);
        return `<option value="${escapeHtml(f.id)}">${escapeHtml(group)} — ${escapeHtml(f.name)}${f.unit ? " (" + escapeHtml(f.unit) + ")" : ""}</option>`;
      }).join("");
      await updateChart();
    };
    const updateChart = async () => {
      const person_id = section.querySelector("#chart-person").value;
      const category_id = section.querySelector("#chart-category").value;
      const field_id = section.querySelector("#chart-field").value;
      const history = await this.request("records/list", {person_id, limit: 50, include_archived_persons: true});
      section.querySelector("#timeline").innerHTML = history.items.map((r) => `<article class="card"><span class="muted">${escapeHtml(r.date)}</span><h3>${escapeHtml(r.title)}</h3><span>${escapeHtml(this.categories.find((c) => c.id === r.category_id)?.name)}</span></article>`).join("") || '<p class="muted">Nenhum registro para esta pessoa.</p>';
      if (!field_id) { section.querySelector("#chart").textContent = "Esta categoria não tem campos numéricos para gráficos."; return; }
      const result = await this.request("charts/query", {person_id, category_id, field_ids: [field_id], from: section.querySelector("#chart-from").value, to: section.querySelector("#chart-to").value});
      const points = result.series[0].points;
      if (!points.length) { section.querySelector("#chart").textContent = "Ainda não há valores para este gráfico."; return; }
      const selectedField = section._chartFields?.find((field) => field.id === field_id);
      const fieldLabel = selectedField
        ? `${describeFieldGroup(selectedField.group_name)} — ${selectedField.name}`
        : result.series[0].name;
      const values = points.map((p) => Number(p.value));
      const rawMinimum = Math.min(...values);
      const rawMaximum = Math.max(...values);
      const padding = (rawMaximum - rawMinimum || Math.max(Math.abs(rawMaximum), 1)) * 0.12;
      const minimum = rawMinimum - padding;
      const maximum = rawMaximum + padding;
      const range = maximum - minimum || 1;
      const width = 760;
      const height = 340;
      const plot = {left: 64, right: 20, top: 42, bottom: 82};
      const plotWidth = width - plot.left - plot.right;
      const plotHeight = height - plot.top - plot.bottom;
      const x = (index) => plot.left + index * plotWidth / Math.max(points.length - 1, 1);
      const y = (value) => plot.top + (maximum - value) * plotHeight / range;
      const ticks = Array.from({length: 5}, (_, index) => minimum + (maximum - minimum) * index / 4);
      const coordinates = points.map((p, index) => `${x(index)},${y(Number(p.value))}`).join(" ");
      const dates = points.map((p, index) => `<text x="${x(index)}" y="${height - plot.bottom + 18}" text-anchor="end" transform="rotate(-42 ${x(index)} ${height - plot.bottom + 18})" class="chart-axis">${escapeHtml(p.date)}</text>`).join("");
      const yAxis = ticks.map((tick) => `<line x1="${plot.left}" x2="${width - plot.right}" y1="${y(tick)}" y2="${y(tick)}" class="chart-grid"/><text x="${plot.left - 10}" y="${y(tick) + 4}" text-anchor="end" class="chart-axis">${escapeHtml(chartNumber(tick))}</text>`).join("");
      const pointsMarkup = points.map((p, index) => `<circle cx="${x(index)}" cy="${y(Number(p.value))}" r="5" fill="var(--primary-color,#03a9f4)"><title>${escapeHtml(p.date)}: ${escapeHtml(p.value)}</title></circle><text x="${x(index)}" y="${y(Number(p.value)) - 11}" text-anchor="middle" class="chart-value">${escapeHtml(chartNumber(p.value))}</text>`).join("");
      section.querySelector("#chart").innerHTML = `<strong>${escapeHtml(fieldLabel)}${result.series[0].unit ? ` (${escapeHtml(result.series[0].unit)})` : ""}</strong><svg viewBox="0 0 ${width} ${height}" role="img" aria-label="Evolução dos valores por data" style="width:100%;max-height:380px"><style>.chart-grid{stroke:var(--divider-color,#d9e1e8);stroke-width:1}.chart-axis{fill:var(--secondary-text-color,#607080);font-size:11px}.chart-value{fill:var(--primary-text-color,#202d3a);font-size:11px;font-weight:700}</style>${yAxis}<line x1="${plot.left}" x2="${plot.left}" y1="${plot.top}" y2="${height - plot.bottom}" class="chart-grid"/><line x1="${plot.left}" x2="${width - plot.right}" y1="${height - plot.bottom}" y2="${height - plot.bottom}" class="chart-grid"/><polyline points="${coordinates}" fill="none" stroke="var(--primary-color,#03a9f4)" stroke-width="3"/>${pointsMarkup}${dates}<text x="${width / 2}" y="${height - 8}" text-anchor="middle" class="chart-axis">Data</text><text x="14" y="${height / 2}" text-anchor="middle" transform="rotate(-90 14 ${height / 2})" class="chart-axis">Valor${result.series[0].unit ? ` (${escapeHtml(result.series[0].unit)})` : ""}</text></svg><p class="muted">${escapeHtml(points[0].date)} — ${escapeHtml(points.at(-1).date)} · ${points.length} ponto(s)</p>`;
    };
    section.querySelector("#chart-person").onchange = updateChart;
    section.querySelector("#chart-category").onchange = updateFields;
    section.querySelector("#chart-field").onchange = updateChart;
    section.querySelector("#chart-from").onchange = updateChart;
    section.querySelector("#chart-to").onchange = updateChart;
    await updateFields();
    this.translateVisible();
  }

  async loadCategoriesView() {
    const section = this.views.categories;
    const all = await this.request("categories/list", {include_archived: true});
    section.innerHTML = '<div class="section-head"><h2>Categorias e campos</h2><button id="create-category">+ Nova categoria</button></div><p class="muted">Organize categorias e defina os campos que aparecem ao criar ou editar um registro.</p><p id="category-error" class="section-error" role="alert" hidden></p><div id="category-cards"></div><div class="section-head"><h2>Tags</h2></div><div id="tag-list" class="panel"></div>';
    section.querySelector("#create-category").onclick = async () => {
      const name = window.prompt("Nome da categoria");
      if (!name) return;
      try { await this.request("categories/create", {data: {name, icon: "mdi:folder"}}); await this.load(); await this.loadCategoriesView(); }
      catch (error) { section.querySelector("#category-error").textContent = error.message || "Não foi possível criar a categoria."; section.querySelector("#category-error").hidden = false; }
    };
    const cards = section.querySelector("#category-cards");
    for (const category of all.items) {
      const fields = await this.request("fields/list", {category_id: category.id, include_archived: true});
      const card = document.createElement("article");
      card.className = "card category-card";
      card.dataset.categoryId = category.id;
      card.innerHTML = `<div class="category-header"><div class="category-title"><h3>${escapeHtml(category.name)}</h3><p class="muted">${fields.items.length} <span>${fields.items.length === 1 ? "campo" : "campos"}</span>${category.archived ? ' · <span>Arquivada</span>' : ""}</p>${category.description ? `<p class="muted">${escapeHtml(category.description)}</p>` : ""}</div><div class="actions"><button class="secondary small" data-action="rename">Editar</button><button class="secondary small" data-action="archive">${category.archived ? "Reativar" : "Arquivar"}</button><button class="danger small" data-action="delete">Excluir</button></div></div><details class="category-fields" ${fields.items.length ? "open" : ""}><summary>Campos personalizados</summary><div class="field-list"></div><button class="secondary small category-add-field" data-action="new-field">+ Campo</button></details>`;
      card.querySelector(".field-list").innerHTML = fields.items.map((field) => `<div class="category-field"><div class="category-field-info"><strong>${escapeHtml(field.name)}</strong><span class="muted"><span>${escapeHtml(field.group_name || "Geral")}</span>${field.unit ? ` · ${escapeHtml(field.unit)}` : ""}${field.required ? ' · <span>Obrigatório</span>' : ""}${field.chart_enabled ? ' · <span>Gráfico</span>' : ""}${field.archived ? ' · <span>Arquivado</span>' : ""}</span></div><div class="category-field-actions"><button class="secondary small" data-field="${escapeHtml(field.id)}" data-action="field-edit">Editar</button><button class="secondary small" data-field="${escapeHtml(field.id)}" data-action="field-archive">${field.archived ? "Reativar" : "Arquivar"}</button><button class="danger small" data-field="${escapeHtml(field.id)}" data-action="field-delete">Excluir</button></div></div>`).join("") || '<p class="muted">Nenhum campo cadastrado.</p>';
      card.onclick = async (event) => {
        const button = event.target.closest("button[data-action]");
        if (!button) return;
        try {
          if (button.dataset.action === "rename") {
            const name = window.prompt("Nome da categoria", category.name);
            if (name === null) return;
            const icon = window.prompt("Ícone Material Design (mdi:...)", category.icon);
            if (icon === null) return;
            const description = window.prompt("Descrição", category.description || "");
            if (description === null) return;
            await this.request("categories/update", {category_id: category.id, expected_updated_at: category.updated_at, data: {name, icon, description}});
          } else if (button.dataset.action === "archive") {
            await this.request("categories/update", {category_id: category.id, expected_updated_at: category.updated_at, data: {archived: !category.archived}});
          } else if (button.dataset.action === "delete") {
            if (!window.confirm("Excluir categoria sem registros ou campos?")) return;
            await this.request("categories/delete", {category_id: category.id});
          } else if (button.dataset.action === "new-field") {
            this.openFieldEditor(category.id);
            return;
          } else if (button.dataset.action === "field-edit") {
            const field = fields.items.find((item) => item.id === button.dataset.field);
            this.openFieldEditor(category.id, field);
            return;
          } else if (button.dataset.action === "field-archive") {
            const field = fields.items.find((item) => item.id === button.dataset.field);
            await this.request("fields/update", {field_id: field.id, expected_updated_at: field.updated_at, data: {archived: !field.archived}});
          } else if (button.dataset.action === "field-delete") {
            if (!window.confirm("Excluir este campo?")) return;
            await this.request("fields/delete", {field_id: button.dataset.field});
          }
          await this.load();
          await this.loadCategoriesView();
        } catch (error) { section.querySelector("#category-error").textContent = error.message || "Não foi possível atualizar categorias."; section.querySelector("#category-error").hidden = false; }
      };
      cards.append(card);
    }
    const tags = await this.request("tags/list");
    section.querySelector("#tag-list").innerHTML = tags.items.map((tag) => `<div style="display:flex;justify-content:space-between;align-items:center;padding:10px 16px;border-bottom:1px solid var(--divider-color,#e2e8ee)"><span>${escapeHtml(tag.name)}</span><span><button class="secondary small" data-id="${escapeHtml(tag.id)}" data-action="rename">Renomear</button> <button class="danger small" data-id="${escapeHtml(tag.id)}" data-action="delete">Excluir</button></span></div>`).join("") || '<p class="empty">Nenhuma tag cadastrada.</p>';
    section.querySelector("#tag-list").onclick = async (event) => {
      const button = event.target.closest("button[data-action]");
      if (!button) return;
      try {
        if (button.dataset.action === "rename") {
          const name = window.prompt("Novo nome da tag");
          if (!name) return;
          await this.request("tags/update", {tag_id: button.dataset.id, name});
        } else {
          if (!window.confirm("Desvincular e excluir esta tag?")) return;
          await this.request("tags/delete", {tag_id: button.dataset.id, confirm_unlink: true});
        }
        await this.loadCategoriesView();
      } catch (error) { section.querySelector("#category-error").textContent = error.message || "Não foi possível atualizar tags."; section.querySelector("#category-error").hidden = false; }
    };
    this.translateVisible();
  }

  openFieldEditor(categoryId, field = null) {
    const old = this.shadowRoot.querySelector("#field-editor");
    if (old) old.remove();
    const editor = document.createElement("form");
    editor.id = "field-editor";
    editor.className = "field-editor";
    editor.innerHTML = `<h3>${field ? "Editar campo" : "Novo campo"}</h3>
      <div class="form-grid"><label>Nome<input name="name" required maxlength="200" value="${escapeHtml(field?.name || "")}"></label>
      <label>Chave interna<input name="field_key" required maxlength="80" value="${escapeHtml(field?.field_key || "")}" ${field ? "disabled" : ""}></label>
      <label>Tipo<select name="type" ${field ? "disabled" : ""}><option value="short_text">Texto curto</option><option value="long_text">Texto longo</option><option value="integer">Número inteiro</option><option value="decimal">Número decimal</option><option value="date">Data</option><option value="boolean">Sim/Não</option><option value="single_select">Seleção única</option><option value="multi_select">Seleção múltipla</option></select></label>
      <label>Unidade<input name="unit" maxlength="40" value="${escapeHtml(field?.unit || "")}"></label>
      <label>Grupo visual<input name="group_name" maxlength="100" value="${escapeHtml(field?.group_name || "")}"></label>
      <label>Ordem<input name="sort_order" type="number" value="${field?.sort_order ?? 0}"></label>
      <label>Opções (uma por linha)<textarea name="options" placeholder="Ex.: Leve&#10;Moderado&#10;Alto"></textarea></label>
      <label><input name="required" type="checkbox" ${field?.required ? "checked" : ""}> Obrigatório</label>
      <label><input name="chart_enabled" type="checkbox" ${field?.chart_enabled ? "checked" : ""}> Incluir em gráficos</label></div>
      <p role="alert" aria-live="assertive"></p><div class="footer"><button type="button" class="secondary" data-action="cancel">Cancelar</button><button type="submit">Salvar campo</button></div>`;
    const options = field?.config?.options || [];
    editor.elements.options.value = options.map((option) => option.label).join("\n");
    editor.elements.type.value = field?.type || "short_text";
    editor.onsubmit = async (event) => {
      event.preventDefault();
      const data = {name: editor.elements.name.value.trim(), unit: editor.elements.unit.value.trim() || null, group_name: editor.elements.group_name.value.trim() || null, sort_order: Number(editor.elements.sort_order.value), required: editor.elements.required.checked, chart_enabled: editor.elements.chart_enabled.checked};
      if (!field) {
        data.field_key = editor.elements.field_key.value.trim();
        data.type = editor.elements.type.value;
      }
      if (["single_select", "multi_select"].includes(field?.type || data.type)) {
        data.config = {...(field?.config || {}), options: editor.elements.options.value.split("\n").map((label) => label.trim()).filter(Boolean).map((label) => options.find((option) => option.label === label) || {id: crypto.randomUUID(), label})};
      }
      const save = editor.querySelector('button[type="submit"]');
      save.disabled = true;
      try {
        if (field) await this.request("fields/update", {field_id: field.id, expected_updated_at: field.updated_at, data});
        else await this.request("fields/create", {category_id: categoryId, data});
        editor.remove();
        await this.loadCategoriesView();
      } catch (error) {
        editor.querySelector('[role="alert"]').textContent = error.message || "Não foi possível salvar o campo.";
      } finally { save.disabled = false; }
    };
    editor.querySelector('[data-action="cancel"]').onclick = () => editor.remove();
    const categoryCard = [...this.views.categories.querySelectorAll("#category-cards > article")].find((card) => card.dataset.categoryId === categoryId);
    (categoryCard || this.views.categories).append(editor);
    editor.elements.name.focus();
    this.translateVisible();
  }

  loadSettingsView() {
    const section = this.views.settings;
    section.innerHTML = '<h2>Configurações</h2><div class="card" style="margin-top:14px"><h3>Backup JSON</h3><p class="muted">O arquivo exportado contém dados sensíveis sem criptografia. Guarde-o em local seguro.</p><button id="export">Exportar</button><label style="margin-top:16px">Importar arquivo JSON<input id="import-file" type="file" accept="application/json,.json"></label><select id="import-mode" style="margin:10px 0"><option value="merge">Mesclar sem sobrescrever</option><option value="replace">Substituir todos os dados</option></select><button id="import">Validar e importar</button></div>';
    section.querySelector("#export").onclick = async () => {
      try {
        const data = await this.request("backup/export");
        const url = URL.createObjectURL(new Blob([JSON.stringify(data, null, 2)], {type: "application/json"}));
        const link = document.createElement("a");
        link.href = url;
        link.download = "health-records-backup.json";
        link.click();
        setTimeout(() => URL.revokeObjectURL(url), 60000);
      } catch (error) { this.notice(error.message, true); }
    };
    section.querySelector("#import").onclick = async () => {
      const file = section.querySelector("#import-file").files[0];
      if (!file) { this.notice("Selecione um arquivo JSON.", true); return; }
      if (file.size > 20 * 1024 * 1024) { this.notice("Arquivo maior que 20 MiB.", true); return; }
      try {
        const envelope = JSON.parse(await file.text());
        const summary = await this.request("backup/validate", {envelope});
        const mode = section.querySelector("#import-mode").value;
        if (!window.confirm(`Backup válido com ${summary.counts.records} registros. ${mode === "replace" ? "Todos os dados atuais serão substituídos e uma cópia do banco será criada." : "Itens divergentes interromperão a importação."} Continuar?`)) return;
        await this.request("backup/import", {envelope, mode, confirm: true});
        this.notice("Importação concluída.");
        await this.load();
      } catch (error) { this.notice(error.message || "Importação inválida.", true); }
    };
    this.translateVisible();
  }

  async rowAction(event) {
    const button = event.target.closest("button[data-action]");
    if (!button) return;
    if (button.dataset.action === "details") {
      const existing = button.closest("tr").nextElementSibling;
      if (existing?.classList.contains("details-row")) { existing.remove(); return; }
      try {
        const record = await this.request("records/get", {record_id: button.dataset.id});
        const detail = document.createElement("tr");
        detail.className = "details-row";
        const cell = document.createElement("td");
        cell.colSpan = 5;
        const description = document.createElement("p");
        description.textContent = record.description || "Sem descrição.";
        cell.append(description);
        for (const reference of record.references) {
          const link = document.createElement("a");
          link.href = reference.url;
          link.target = "_blank";
          link.rel = "noopener noreferrer";
          link.textContent = `${reference.name} ↗`;
          cell.append(link, document.createTextNode("  "));
        }
        detail.append(cell);
        button.closest("tr").after(detail);
      } catch (error) { this.notice(error.message || "Não foi possível abrir o registro.", true); }
      return;
    }
    if (button.dataset.action === "edit") {
      try { await this.openEditor(button.dataset.id); } catch (error) { this.notice(error.message, true); }
      return;
    }
    if (!window.confirm("Excluir este registro definitivamente? Esta ação não pode ser desfeita.")) return;
    button.disabled = true;
    try {
      await this.request("records/delete", {record_id: button.dataset.id, confirm: true});
      this.notice("Registro excluído.");
      await this.loadRecords();
    } catch (error) { this.notice(error.message || "Não foi possível excluir.", true); }
    finally { button.disabled = false; }
  }

  async openEditor(id = null) {
    const form = this.shadowRoot.querySelector("#form");
    form.reset();
    form.elements.namedItem("person_id").innerHTML = this.people.map((p) => `<option value="${escapeHtml(p.id)}">${escapeHtml(p.name)}</option>`).join("");
    form.elements.namedItem("category_id").innerHTML = this.categories.map((c) => `<option value="${escapeHtml(c.id)}">${escapeHtml(c.name)}</option>`).join("");
    form.querySelector('[role="alert"]').textContent = "";
    this.shadowRoot.querySelector("#references").replaceChildren();
    this.editing = id ? await this.request("records/get", {record_id: id}) : null;
    this.shadowRoot.querySelector("#form-title").textContent = id ? "Editar registro" : "Novo registro";
    if (this.editing) {
      if (!this.people.some((p) => p.id === this.editing.person_id)) {
        const people = await this.request("persons/list", {include_archived: true});
        const person = people.items.find((p) => p.id === this.editing.person_id);
        if (person) form.elements.namedItem("person_id").add(new Option(person.name + " (arquivada)", person.id));
      }
      if (!this.categories.some((c) => c.id === this.editing.category_id)) {
        const categories = await this.request("categories/list", {include_archived: true});
        const category = categories.items.find((c) => c.id === this.editing.category_id);
        if (category) form.elements.namedItem("category_id").add(new Option(category.name + " (arquivada)", category.id));
      }
      for (const name of ["person_id", "category_id", "date", "title", "description", "professional", "location"]) {
        form.elements.namedItem(name).value = this.editing[name] ?? "";
      }
      form.elements.namedItem("tags").value = this.editing.tags.join(", ");
      for (const reference of this.editing.references) this.addReference(reference);
    } else {
      const zone = this._hass.config?.time_zone;
      form.elements.namedItem("date").value = zone
        ? (() => {
            const parts = Object.fromEntries(new Intl.DateTimeFormat("en-US", {timeZone: zone, year: "numeric", month: "2-digit", day: "2-digit"}).formatToParts(new Date()).map((part) => [part.type, part.value]));
            return `${parts.year}-${parts.month}-${parts.day}`;
          })()
        : new Date(Date.now() - new Date().getTimezoneOffset() * 60000).toISOString().slice(0, 10);
    }
    await this.loadFields();
    this.translateVisible();
    this.dirty = false;
    this.shadowRoot.querySelector("#editor").showModal();
  }

  async loadFields() {
    const category_id = this.shadowRoot.querySelector('#form select[name="category_id"]').value;
    const result = await this.request("fields/list", {category_id, include_archived: Boolean(this.editing && this.editing.category_id === category_id)});
    if (this.shadowRoot.querySelector('#form select[name="category_id"]').value !== category_id) return;
    this.fields = result.items;
    const area = this.shadowRoot.querySelector("#fields");
    area.replaceChildren();
    const groups = new Map();
    for (const field of this.fields) {
      const groupName = field.group_name || "Geral";
      if (!groups.has(groupName)) {
        const group = document.createElement("div");
        group.className = "field-group";
        const heading = document.createElement("h3");
        heading.textContent = groupName;
        group.append(heading);
        groups.set(groupName, group);
        area.append(group);
      }
      const label = document.createElement("label");
      label.textContent = `${field.name}${field.unit ? " (" + field.unit + ")" : ""}`;
      const input = ["boolean", "single_select", "multi_select"].includes(field.type) ? document.createElement("select") : field.type === "long_text" ? document.createElement("textarea") : document.createElement("input");
      input.dataset.fieldId = field.id;
      if (input.tagName === "INPUT") input.type = field.type === "date" ? "date" : ["integer", "decimal"].includes(field.type) ? "number" : "text";
      if (field.type === "decimal") input.step = "any";
      if (field.type === "integer") input.step = "1";
      input.required = Boolean(field.required);
      const value = this.editing?.custom_values?.[field.id];
      if (field.archived) input.disabled = true;
      if (field.type === "boolean") {
        input.innerHTML = '<option value="">Não informado</option><option value="true">Sim</option><option value="false">Não</option>';
        input.value = value === undefined ? "" : String(value);
      } else if (field.type === "single_select" || field.type === "multi_select") {
        if (field.type === "multi_select") { input.multiple = true; input.size = Math.min(Math.max(field.config.options?.length || 2, 2), 6); }
        else input.innerHTML = '<option value="">Selecione</option>';
        for (const option of field.config.options || []) {
          const element = document.createElement("option");
          element.value = option.id;
          element.textContent = option.label;
          element.disabled = Boolean(option.archived);
          element.selected = field.type === "multi_select" ? Array.isArray(value) && value.includes(option.id) : value === option.id;
          input.append(element);
        }
      } else if (value !== undefined && value !== null) input.value = String(value);
      label.append(input);
      groups.get(groupName).append(label);
    }
    this.shadowRoot.querySelector("#custom-fields").hidden = this.fields.length === 0;
  }

  addReference(reference = {}) {
    const row = document.createElement("div");
    row.className = "reference";
    row.innerHTML = '<label>Nome<input class="ref-name" maxlength="200" required></label><label>URL<input class="ref-url" type="url" maxlength="4096" required></label><button type="button" class="danger small" aria-label="Remover link">Remover</button>';
    row.querySelector(".ref-name").value = reference.name || "";
    row.querySelector(".ref-url").value = reference.url || "";
    row.querySelector("button").onclick = () => row.remove();
    this.shadowRoot.querySelector("#references").append(row);
  }

  closeEditor() {
    if (this.dirty && !window.confirm("Descartar alterações não salvas?")) return;
    this.shadowRoot.querySelector("#editor").close();
    this.editing = null;
    this.dirty = false;
  }

  async save(event) {
    event.preventDefault();
    const form = event.currentTarget;
    const button = this.shadowRoot.querySelector("#save");
    const alert = form.querySelector('[role="alert"]');
    const values = Object.fromEntries(new FormData(form));
    const record = {...values, tags: values.tags.split(",").map((tag) => tag.trim()).filter(Boolean), references: [], custom_values: {}};
    if (this.editing && this.editing.category_id !== record.category_id &&
        !window.confirm("Mudar a categoria pode remover valores de campos incompatíveis. Continuar?")) return;
    if (this.editing && Object.keys(this.editing.custom_values).some((id) => !this.fields.some((field) => field.id === id)) &&
        !window.confirm("Este registro contém valores de campos não exibidos. Salvá-lo removerá esses valores. Continuar?")) return;
    for (const row of this.shadowRoot.querySelectorAll(".reference")) {
      record.references.push({name: row.querySelector(".ref-name").value.trim(), url: row.querySelector(".ref-url").value.trim()});
    }
    for (const field of this.fields) {
      const input = this.shadowRoot.querySelector(`[data-field-id="${field.id}"]`);
      if (field.type === "boolean") {
        if (input.value !== "") record.custom_values[field.id] = input.value === "true";
      } else if (field.type === "multi_select") {
        const values = [...input.selectedOptions].map((option) => option.value);
        if (values.length) record.custom_values[field.id] = values;
      } else if (input.value !== "") {
        record.custom_values[field.id] = ["integer", "decimal"].includes(field.type) ? Number(input.value) : input.value;
      }
    }
    button.disabled = true;
    button.textContent = "Salvando…";
    alert.textContent = "";
    try {
      if (this.editing) await this.request("records/update", {record_id: this.editing.id, expected_updated_at: this.editing.updated_at, record, confirm_discard_values: this.editing.category_id !== record.category_id});
      else await this.request("records/create", {record});
      this.dirty = false;
      this.closeEditor();
      this.notice("Registro salvo.");
      try { await this.loadRecords(); } catch (_) { this.notice("Registro salvo. Atualize a página para ver a lista."); }
    } catch (error) {
      alert.textContent = error.message || "Não foi possível salvar.";
    } finally {
      button.disabled = false;
      button.textContent = "Salvar";
    }
  }
}

if (!customElements.get("health-records-panel-v2")) {
  customElements.define("health-records-panel-v2", HealthRecordsPanel);
}
