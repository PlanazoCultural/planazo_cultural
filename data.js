const MUNICIPIOS_DATA = {
  ...DATA_CAPITAL,
  ...DATA_COSTA,
  ...DATA_AXARQUIA,
  ...DATA_GUADALHORCE,
  ...DATA_RONDA,
  ...DATA_ANTEQUERA
};

const TOWN_SOURCES = {
  "Diputación de Málaga": { label: "Culturama · Diputación de Málaga", url: "https://www.malaga.es/culturama/" }
};

const ADDITIONAL_TOWN_SOURCES = {
  "Málaga Capital": [
    { label: "La Térmica · Diputación de Málaga", url: "https://latermicamalaga.com/agenda/" },
    { label: "Centre Pompidou Málaga", url: "https://centrepompidou-malaga.eu/agenda/" },
    { label: "Museo Carmen Thyssen Málaga", url: "https://carmenthyssenmalaga.org/actividades" },
    { label: "Museo de Málaga · Junta de Andalucía", url: "https://www.museosdeandalucia.es/web/museodemalaga/actualidad" }
  ]
};

const DEFAULT_EVENTS = [];
let autoEventId = 1;

Object.entries(MUNICIPIOS_DATA).forEach(([town, info]) => {
  if (info.oficial) {
    TOWN_SOURCES[town] = info.oficial;
  }
  info.eventos.forEach(ev => {
    DEFAULT_EVENTS.push({
      id: autoEventId++,
      town: town,
      comarca: info.comarca,
      ...ev
    });
  });
});