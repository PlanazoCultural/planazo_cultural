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