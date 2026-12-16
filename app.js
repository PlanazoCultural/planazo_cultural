const customEvents = JSON.parse(localStorage.getItem("planazo_custom_v1")) || [];
let events = [...customEvents, ...DEFAULT_EVENTS];
let savedIds = JSON.parse(localStorage.getItem("planazo_saved_v6")) || [1, 35, 92];

const nowInit = new Date();
let currentYear = nowInit.getFullYear();
let currentMonth = nowInit.getMonth(); // 0 = Enero, 11 = Diciembre
let selectedDate = null;
let currentFilteredEvents = [];
let isReading = false;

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
  const onlyCustom = events.filter(ev => ev.isCustom);
  localStorage.setItem("planazo_custom_v1", JSON.stringify(onlyCustom));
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

function escapeHTML(str) {
  return String(str)
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;")
    .replace(/'/g, "&#39;");
}

function toggleTextSize() {
  const isLarge = document.documentElement.classList.toggle("large-text");
  const btn = document.getElementById("btnTextSize");
  btn.classList.toggle("active", isLarge);
  btn.setAttribute("aria-pressed", String(isLarge));
  btn.textContent = isLarge ? "Aa Letra Normal" : "Aa Letra Grande";
  showToast(isLarge ? "Tamaño de letra ampliado activado" : "Tamaño de letra estándar");
}

// --- ACCESIBILIDAD: LECTURA EN VOZ ALTA (WEB SPEECH API) ---
function resetVoiceButton() {
  isReading = false;
  const btn = document.getElementById("readPageBtn");
  if (btn) {
    btn.classList.remove("active");
    btn.textContent = "🔊 Escuchar cartelera";
    btn.setAttribute("aria-pressed", "false");
  }
}

function speakText(text) {
  if (!("speechSynthesis" in window)) {
    showToast("Tu navegador no soporta lectura en voz alta");
    return;
  }

  window.speechSynthesis.cancel();
  const utterance = new SpeechSynthesisUtterance(text);
  utterance.lang = "es-ES";
  utterance.rate = 0.95;
  utterance.onend = resetVoiceButton;
  utterance.onerror = resetVoiceButton;
  window.speechSynthesis.speak(utterance);
}

function toggleVoiceReading() {
  if (!("speechSynthesis" in window)) {
    showToast("Tu navegador no soporta lectura en voz alta");
    return;
  }

  if (isReading || window.speechSynthesis.speaking) {
    window.speechSynthesis.cancel();
    resetVoiceButton();
    showToast("Lectura detenida");
    return;
  }

  if (currentFilteredEvents.length === 0) {
    speakText("No hay actividades culturales disponibles con los filtros actuales.");
    return;
  }

  isReading = true;
  const btn = document.getElementById("readPageBtn");
  if (btn) {
    btn.classList.add("active");
    btn.textContent = "⏹ Detener voz";
    btn.setAttribute("aria-pressed", "true");
  }

  const sample = currentFilteredEvents.slice(0, 10);
  let script = `Mostrando ${currentFilteredEvents.length} ${currentFilteredEvents.length === 1 ? "plan disponible" : "planes disponibles"}. `;
  if (currentFilteredEvents.length > 10) {
    script += "Te leo los 10 primeros: ";
  }

  sample.forEach((ev, index) => {
    const priceText = ev.price === 0 ? "Entrada gratuita" : `Precio ${ev.price.toFixed(2).replace(".", ",")} euros`;
    script += `Plan ${index + 1}: ${ev.title}, en ${ev.town}, el ${formatDateES(ev.date)} a las ${ev.time}. ${priceText}. `;
  });

  speakText(script);
}

function readSingleEvent(id) {
  const ev = events.find(item => item.id === id);
  if (!ev) return;

  const btn = document.getElementById("readPageBtn");
  isReading = true;
  if (btn) {
    btn.classList.add("active");
    btn.textContent = "⏹ Detener voz";
    btn.setAttribute("aria-pressed", "true");
  }

  const priceText = ev.price === 0 ? "Entrada gratuita" : `Precio ${ev.price.toFixed(2).replace(".", ",")} euros`;
  const script = `${ev.title}. En ${ev.town}, ${ev.comarca}. Fecha: ${formatDateES(ev.date)} a las ${ev.time}. Público: ${ev.age}. ${priceText}. ${ev.desc}`;
  speakText(script);
}

function renderComarcasBar() {
  const bar = document.getElementById("comarcasBar");
  const currentComarca = document.getElementById("filterComarca").value;

  bar.innerHTML = COMARCAS_LIST.map(c => {
    const count = c.key === "Todas"
      ? events.length
      : events.filter(ev => ev.comarca === c.key).length;
    const isActive = currentComarca === c.key;

    return `
      <button type="button" class="comarca-pill ${isActive ? "active" : ""}" aria-pressed="${isActive}" onclick="selectComarcaCard('${c.key}')">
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
    towns.map(t => `<option value="${escapeHTML(t)}">${escapeHTML(t)}</option>`).join("");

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
    html += `<div class="cal-day empty" aria-hidden="true"></div>`;
  }

  for (let day = 1; day <= daysInMonth; day++) {
    const mm = String(currentMonth + 1).padStart(2, "0");
    const dd = String(day).padStart(2, "0");
    const iso = `${currentYear}-${mm}-${dd}`;
    const hasEventsBool = eventDates.has(iso);
    const hasEv = hasEventsBool ? "has-events" : "";
    const isSelectedBool = selectedDate === iso;
    const isSelected = isSelectedBool ? "selected" : "";
    const ariaLabel = `${day} de ${MONTH_NAMES[currentMonth]} de ${currentYear}${hasEventsBool ? ", con actividades" : ""}`;

    html += `
      <button type="button" class="cal-day ${hasEv} ${isSelected}" aria-label="${ariaLabel}" aria-pressed="${isSelectedBool}" onclick="selectDate('${iso}')">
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
  currentFilteredEvents = filtered;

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
    const safeTitle = escapeHTML(ev.title);
    const safeTown = escapeHTML(ev.town);
    const safeDesc = escapeHTML(ev.desc);

    return `
      <article class="event-card">
        <div>
          <div class="badges">
            ${ev.isCustom ? '<span class="badge badge-custom">⭐ Mi plan personal</span>' : ''}
            <span class="badge badge-cat">${escapeHTML(ev.category)}</span>
            <span class="badge badge-age">${escapeHTML(ev.age)}</span>
            <span class="badge ${ev.price === 0 ? 'badge-free' : 'badge-paid'}">
              ${ev.price === 0 ? 'Gratis' : ev.price.toFixed(2).replace('.', ',') + ' €'}
            </span>
          </div>
          <h3 class="event-title">${safeTitle}</h3>
          <div class="event-meta">
            <span>📍 <strong>${safeTown}</strong> (${escapeHTML(ev.comarca)})</span>
            <span>📅 ${formatDateES(ev.date)} · 🕒 ${escapeHTML(ev.time)} h</span>
          </div>
          <p class="event-desc">${safeDesc}</p>
          ${sourceInfo ? `
            <a href="${sourceInfo.url}" target="_blank" rel="noopener noreferrer" class="card-source-link">
              🔗 Web oficial: ${sourceInfo.label} ↗
            </a>
          ` : ''}
        </div>
        <div class="card-footer">
          <button type="button" class="btn-voice-card" aria-label="Escuchar detalles de ${safeTitle}" title="Escuchar actividad" onclick="readSingleEvent(${ev.id})">
            🔊
          </button>
          ${ev.isCustom ? `
            <button type="button" class="btn-delete-card" aria-label="Eliminar plan personal ${safeTitle}" title="Eliminar plan personal" onclick="deleteCustomEvent(${ev.id})">
              🗑️ Eliminar
            </button>
          ` : ''}
          <button type="button" class="btn-save ${isSaved ? 'saved' : ''}" aria-pressed="${isSaved}" aria-label="${isSaved ? 'Quitar' : 'Añadir'} ${safeTitle} de Mi Planazo" onclick="toggleSave(${ev.id})">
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

function deleteCustomEvent(id) {
  events = events.filter(ev => ev.id !== id);
  savedIds = savedIds.filter(savedId => savedId !== id);
  saveStorage();
  populateTownSelect();
  renderComarcasBar();
  renderCalendar();
  renderEvents();
  renderPlan();
  showToast("Plan personal eliminado");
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

  list.innerHTML = savedEvents.map(ev => {
    const safeTitle = escapeHTML(ev.title);
    const removeAction = ev.isCustom ? `deleteCustomEvent(${ev.id})` : `toggleSave(${ev.id})`;
    return `
      <li class="plan-item">
        <div>
          <strong>${safeTitle}</strong>
          <div style="color:var(--muted); font-size:0.82rem;">
            ${formatDateES(ev.date)} (${escapeHTML(ev.time)}) · ${escapeHTML(ev.town)} · <strong>${ev.price === 0 ? 'Gratis' : ev.price + ' €'}</strong>
          </div>
        </div>
        <button type="button" class="btn-remove no-print" title="Quitar" aria-label="Quitar ${safeTitle} de Mi Planazo" onclick="${removeAction}">✕</button>
      </li>
    `;
  }).join("");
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
  document.getElementById("newDate").value = selectedDate || getTodayISO();
  document.getElementById("eventModal").classList.add("open");
  document.getElementById("newTitle").focus();
}

function closeModal() {
  document.getElementById("eventModal").classList.remove("open");
}

document.addEventListener("keydown", (e) => {
  if (e.key === "Escape" && document.getElementById("eventModal").classList.contains("open")) {
    closeModal();
  }
});

function addEvent(e) {
  e.preventDefault();
  const newEv = {
    id: Date.now(),
    isCustom: true,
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
  if (!savedIds.includes(newEv.id)) {
    savedIds.push(newEv.id);
  }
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
  renderPlan();
  showToast(`¡"${newEv.title}" añadido a Mi Planazo!`);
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
