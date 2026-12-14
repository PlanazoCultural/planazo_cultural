let events = JSON.parse(localStorage.getItem("planazo_events_v6")) || DEFAULT_EVENTS;
let savedIds = JSON.parse(localStorage.getItem("planazo_saved_v6")) || [1, 35, 92];

let currentYear = 2026;
let currentMonth = 11; // 0 = Enero, 11 = Diciembre
let selectedDate = null;

const MONTH_NAMES = [
  "Enero", "Febrero", "Marzo", "Abril", "Mayo", "Junio",
  "Julio", "Agosto", "Septiembre", "Octubre", "Noviembre", "Diciembre"
];

const COMARCAS_LIST = [
  { key: "Todas", label: "🌍 Toda la provincia" },
  { key: "Málaga Capital", label: "🏛️ Málaga Capital" },
  { key: "Costa del Sol", label: "🏖️ Costa del Sol" },
  { key: "Axarquía", label: "🍇 Axarquía" },
  { key: "Valle del Guadalhorce", label: "🍊 Guadalhorce" },
  { key: "Serranía de Ronda", label: "⛰️ Serranía de Ronda" },
  { key: "Comarca de Antequera", label: "🏛️ Antequera" }
];

function saveStorage() {
  localStorage.setItem("planazo_events_v6", JSON.stringify(events));
  localStorage.setItem("planazo_saved_v6", JSON.stringify(savedIds));
}

function showToast(msg) {
  const toast = document.getElementById("toast");
  toast.textContent = msg;
  toast.classList.add("show");
  setTimeout(() => toast.classList.remove("show"), 2600);
}

function formatDateES(isoDate) {
  const [y, m, d] = isoDate.split("-");
  return `${d}/${m}/${y}`;
}

function toggleTextSize() {
  const isLarge = document.documentElement.classList.toggle("large-text");
  const btn = document.getElementById("btnTextSize");
  btn.classList.toggle("active", isLarge);
  btn.textContent = isLarge ? "Aa Letra Normal" : "Aa Letra Grande";
  showToast(isLarge ? "Tamaño de letra ampliado activado" : "Tamaño de letra estándar");
}

function renderComarcasBar() {
  const bar = document.getElementById("comarcasBar");
  const currentComarca = document.getElementById("filterComarca").value;

  bar.innerHTML = COMARCAS_LIST.map(c => {
    const count = c.key === "Todas"
      ? events.length
      : events.filter(ev => ev.comarca === c.key).length;
    const isActive = currentComarca === c.key ? "active" : "";

    return `
      <button type="button" class="comarca-pill ${isActive}" onclick="selectComarcaCard('${c.key}')">
        <span class="comarca-pill-title">${c.label}</span>
        <span class="comarca-pill-count">${count} actividades</span>
      </button>
    `;
  }).join("");
}

function selectComarcaCard(comarcaKey) {
  document.getElementById("filterComarca").value = comarcaKey;
  populateTownSelect();
  renderComarcasBar();
  renderEvents();
}

function populateTownSelect() {
  const comarca = document.getElementById("filterComarca").value;
  const townSelect = document.getElementById("filterTown");
  const previousTown = townSelect.value;

  const relevantEvents = comarca === "Todas"
    ? events
    : events.filter(ev => ev.comarca === comarca);

  const towns = [...new Set(relevantEvents.map(ev => ev.town))].sort((a, b) => a.localeCompare(b, "es"));

  townSelect.innerHTML = `<option value="Todos">Todos los municipios (${towns.length})</option>` +
    towns.map(t => `<option value="${t}">${t}</option>`).join("");

  if (towns.includes(previousTown)) {
    townSelect.value = previousTown;
  }
}

function renderCalendar() {
  const title = document.getElementById("calendarMonthTitle");
  const grid = document.getElementById("calendarGrid");
  const showPast = document.getElementById("showPastEvents")?.checked || false;
  const todayISO = getTodayISO();

  title.textContent = `${MONTH_NAMES[currentMonth]} ${currentYear}`;

  const firstDay = new Date(currentYear, currentMonth, 1).getDay();
  const startOffset = (firstDay === 0) ? 6 : firstDay - 1;
  const daysInMonth = new Date(currentYear, currentMonth + 1, 0).getDate();
  const visibleEvents = showPast ? events : events.filter(ev => ev.date >= todayISO);
  const eventDates = new Set(visibleEvents.map(ev => ev.date));

  let html = "";
  for (let i = 0; i < startOffset; i++) {
    html += `<div class="cal-day empty"></div>`;
  }

  for (let day = 1; day <= daysInMonth; day++) {
    const mm = String(currentMonth + 1).padStart(2, "0");
    const dd = String(day).padStart(2, "0");
    const iso = `${currentYear}-${mm}-${dd}`;
    const hasEv = eventDates.has(iso) ? "has-events" : "";
    const isSelected = selectedDate === iso ? "selected" : "";

    html += `
      <button type="button" class="cal-day ${hasEv} ${isSelected}" onclick="selectDate('${iso}')">
        ${day}
      </button>
    `;
  }
  grid.innerHTML = html;
}

function changeMonth(delta) {
  currentMonth += delta;
  if (currentMonth < 0) {
    currentMonth = 11;
    currentYear--;
  } else if (currentMonth > 11) {
    currentMonth = 0;
    currentYear++;
  }
  renderCalendar();
}

function selectDate(isoDate) {
  selectedDate = (selectedDate === isoDate) ? null : isoDate;
  renderCalendar();
  renderEvents();
}

function clearDateFilter() {
  selectedDate = null;
  renderCalendar();
  renderEvents();
}

function renderEvents() {
  const comarca = document.getElementById("filterComarca").value;
  const town = document.getElementById("filterTown").value;
  const age = document.getElementById("filterAge").value;
  const category = document.getElementById("filterCategory").value;
  const query = document.getElementById("searchInput").value.trim().toLowerCase();
  const onlyFree = document.getElementById("onlyFree").checked;
  const showPast = document.getElementById("showPastEvents")?.checked || false;
  const todayISO = getTodayISO();

  const filtered = events.filter(ev => {
    const matchUpcoming = showPast || ev.date >= todayISO;
    const matchDate = !selectedDate || ev.date === selectedDate;
    const matchComarca = comarca === "Todas" || ev.comarca === comarca;
    const matchTown = town === "Todos" || ev.town === town;
    const matchAge = age === "Todos" || ev.age === age;
    const matchCat = category === "Todas" || ev.category === category;
    const matchFree = !onlyFree || ev.price === 0;
    const matchQuery = !query ||
      ev.title.toLowerCase().includes(query) ||
      ev.town.toLowerCase().includes(query) ||
      ev.desc.toLowerCase().includes(query);

    return matchUpcoming && matchDate && matchComarca && matchTown && matchAge && matchCat && matchFree && matchQuery;
  });

  filtered.sort((a, b) => a.date.localeCompare(b.date) || a.time.localeCompare(b.time));

  const dateLabel = selectedDate ? ` · Fecha: ${formatDateES(selectedDate)}` : "";
  const townLabel = town !== "Todos" ? ` en ${town}` : (comarca !== "Todas" ? ` en ${comarca}` : "");
  document.getElementById("resultsTitle").textContent =
    `${filtered.length} ${filtered.length === 1 ? 'plan disponible' : 'planes disponibles'}${townLabel}${dateLabel}`;

  const uniqueTowns = [...new Set(filtered.map(ev => ev.town))].sort((a, b) => a.localeCompare(b, "es"));
  const sourcesBar = document.getElementById("officialSourcesBar");
  const dipu = TOWN_SOURCES["Diputación de Málaga"];

  const townLinksHtml = uniqueTowns
    .filter(t => TOWN_SOURCES[t])
    .map(t => `
      <a href="${TOWN_SOURCES[t].url}" target="_blank" rel="noopener noreferrer" class="source-chip">
        🏛️ ${TOWN_SOURCES[t].label} ↗
      </a>
    `).join("");

  sourcesBar.innerHTML = `
    <span class="sources-title">Fuentes oficiales:</span>
    <a href="${dipu.url}" target="_blank" rel="noopener noreferrer" class="source-chip source-provincial">
      🌐 ${dipu.label} ↗
    </a>
    ${townLinksHtml}
  `;

  const grid = document.getElementById("eventsGrid");

  if (filtered.length === 0) {
    grid.innerHTML = `
      <div class="empty-state">
        <h3>No hay actividades con esos filtros</h3>
        <p style="margin-top:0.4rem;">Prueba a elegir otra fecha en el calendario o pulsa "Limpiar todos los filtros".</p>
      </div>
    `;
    return;
  }

  grid.innerHTML = filtered.map(ev => {
    const isSaved = savedIds.includes(ev.id);
    const sourceInfo = TOWN_SOURCES[ev.town];

    return `
      <article class="event-card">
        <div>
          <div class="badges">
            <span class="badge badge-cat">${ev.category}</span>
            <span class="badge badge-age">${ev.age}</span>
            <span class="badge ${ev.price === 0 ? 'badge-free' : 'badge-paid'}">
              ${ev.price === 0 ? 'Gratis' : ev.price.toFixed(2).replace('.', ',') + ' €'}
            </span>
          </div>
          <h3 class="event-title">${ev.title}</h3>
          <div class="event-meta">
            <span>📍 <strong>${ev.town}</strong> (${ev.comarca})</span>
            <span>📅 ${formatDateES(ev.date)} · 🕒 ${ev.time} h</span>
          </div>
          <p class="event-desc">${ev.desc}</p>
          ${sourceInfo ? `
            <a href="${sourceInfo.url}" target="_blank" rel="noopener noreferrer" class="card-source-link">
              🔗 Web oficial: ${sourceInfo.label} ↗
            </a>
          ` : ''}
        </div>
        <div class="card-footer">
          <button class="btn-save ${isSaved ? 'saved' : ''}" onclick="toggleSave(${ev.id})">
            ${isSaved ? '✓ En Mi Planazo' : '+ Añadir a Mi Planazo'}
          </button>
        </div>
      </article>
    `;
  }).join("");
}

function toggleSave(id) {
  if (savedIds.includes(id)) {
    savedIds = savedIds.filter(item => item !== id);
    showToast("Eliminado de Mi Planazo");
  } else {
    savedIds.push(id);
    showToast("¡Añadido a Mi Planazo!");
  }
  saveStorage();
  renderEvents();
  renderPlan();
}

function renderPlan() {
  const savedEvents = events
    .filter(ev => savedIds.includes(ev.id))
    .sort((a, b) => a.date.localeCompare(b.date));

  const totalCost = savedEvents.reduce((sum, ev) => sum + Number(ev.price), 0);

  document.getElementById("planCount").textContent = `${savedEvents.length} ${savedEvents.length === 1 ? 'plan' : 'planes'}`;
  document.getElementById("statTotal").textContent = savedEvents.length;
  document.getElementById("statCost").textContent = totalCost.toFixed(2).replace('.', ',') + " €";

  const list = document.getElementById("planList");
  if (savedEvents.length === 0) {
    list.innerHTML = `<li style="color:var(--muted); font-size:0.88rem; text-align:center; padding:1rem 0;">Aún no has guardado ningún plan.</li>`;
    return;
  }

  list.innerHTML = savedEvents.map(ev => `
    <li class="plan-item">
      <div>
        <strong>${ev.title}</strong>
        <div style="color:var(--muted); font-size:0.82rem;">
          ${formatDateES(ev.date)} (${ev.time}) · ${ev.town} · <strong>${ev.price === 0 ? 'Gratis' : ev.price + ' €'}</strong>
        </div>
      </div>
      <button class="btn-remove no-print" title="Quitar" onclick="toggleSave(${ev.id})">✕</button>
    </li>
  `).join("");
}

function clearPlan() {
  savedIds = [];
  saveStorage();
  renderEvents();
  renderPlan();
  showToast("Agenda vaciada");
}

function resetFilters() {
  selectedDate = null;
  document.getElementById("filterComarca").value = "Todas";
  document.getElementById("filterTown").value = "Todos";
  document.getElementById("filterAge").value = "Todos";
  document.getElementById("filterCategory").value = "Todas";
  document.getElementById("searchInput").value = "";
  document.getElementById("onlyFree").checked = false;
  if (document.getElementById("showPastEvents")) {
    document.getElementById("showPastEvents").checked = false;
  }
  populateTownSelect();
  renderComarcasBar();
  renderCalendar();
  renderEvents();
}

function openModal() {
  document.getElementById("newDate").value = selectedDate || "2026-12-12";
  document.getElementById("eventModal").classList.add("open");
}

function closeModal() {
  document.getElementById("eventModal").classList.remove("open");
}

function addEvent(e) {
  e.preventDefault();
  const newEv = {
    id: Date.now(),
    title: document.getElementById("newTitle").value.trim(),
    town: document.getElementById("newTown").value.trim(),
    comarca: document.getElementById("newComarca").value,
    date: document.getElementById("newDate").value,
    time: document.getElementById("newTime").value,
    age: document.getElementById("newAge").value,
    category: document.getElementById("newCategory").value,
    price: parseFloat(document.getElementById("newPrice").value) || 0,
    desc: document.getElementById("newDesc").value.trim()
  };

  events.unshift(newEv);
  saveStorage();
  document.getElementById("eventForm").reset();
  closeModal();

  const [y, m] = newEv.date.split("-");
  currentYear = parseInt(y, 10);
  currentMonth = parseInt(m, 10) - 1;
  selectedDate = newEv.date;

  populateTownSelect();
  renderComarcasBar();
  renderCalendar();
  renderEvents();
  showToast(`¡Evento publicado en ${newEv.town}!`);
}

function getTodayISO() {
  const now = new Date();
  const y = now.getFullYear();
  const m = String(now.getMonth() + 1).padStart(2, "0");
  const d = String(now.getDate()).padStart(2, "0");
  return `${y}-${m}-${d}`;
}

renderComarcasBar();
populateTownSelect();
renderCalendar();
renderEvents();
renderPlan();