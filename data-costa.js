const DATA_COSTA = {
  "Benalmádena": {
    comarca: "Costa del Sol",
    oficial: { label: "Ayuntamiento de Benalmádena", url: "https://www.benalmadena.es/" },
    eventos: [
      { title: "Festival Internacional de Navidad de Benalmádena", date: "2026-12-11", time: "18:30", age: "Todos los públicos", category: "Fiestas y Tradiciones", price: 0, desc: "Programación municipal de Benalmádena. Música internacional, gastronomía navideña y actuaciones culturales en directo." },
      { title: "Feria de Artesanía y Mercado Navideño de Puerto Marina", date: "2026-12-19", time: "12:00", age: "Todos los públicos", category: "Fiestas y Tradiciones", price: 0, desc: "Puerto Marina (Ayuntamiento de Benalmádena). Mercado artesanal junto al mar, pasacalles musicales y animación familiar." },
      { title: "Campamento Tecnológico y Robótica de Navidad", date: "2026-12-28", time: "09:30", age: "Infantil y Familiar", category: "Talleres y Cultura", price: 15, desc: "Centro Innova de Arroyo de la Miel (Ayuntamiento de Benalmádena). Iniciación a la programación, impresión 3D y robótica educativa." }
    ]
  },
  "Estepona": {
    comarca: "Costa del Sol",
    oficial: { label: "Ayuntamiento de Estepona", url: "https://ayuntamiento.estepona.es/" },
    eventos: [
      { title: "Ruta Oficial de Fachadas y Belenes Municipales", date: "2026-12-14", time: "17:00", age: "Todos los públicos", category: "Exposiciones y Museos", price: 0, desc: "Calles y barrios de Estepona (Bando Concursos de Navidad 2026). Recorrido por fachadas decoradas y belenes familiares." },
      { title: "La Casa de Las Tejerinas acogerá una exposición de alumnos del IES Mar de Alborán a beneficio de la Asociación de Alzhei", date: "2026-12-17", time: "19:00", age: "Todos los públicos", category: "Teatro y Cuentacuentos", price: 0, desc: "La muestra artística ‘La memoria en colores’ se inaugurará el 17 de diciembre, a las 18.30 horas. La recaudación por la venta de las obras y las aportaciones de la fila 0 se destinarán íntegramente a la asociación" },
      { title: "La fantasía de los títeres llega al Centro Cultural Padre Manuel con ‘Peneque, el sueño de los títeres en Navidad’", date: "2026-12-18", time: "17:30", age: "Todos los públicos", category: "Teatro y Cuentacuentos", price: 0, desc: "El héroe ‘Peneque, El Valiente’ se encontrará con el público infantil y familiar el próximo viernes 18 de diciembre, a las 17:30 y 19:00 horas" },
      { title: "Raya Real presenta en el Teatro Auditorio Felipe VI el concierto navideño ‘Con Alegría’", date: "2026-12-20", time: "20:00", age: "Todos los públicos", category: "Música y Flamenco", price: 0, desc: "La actuación tendrá lugar el domingo 20 de diciembre, a las 20:00 horas, con un gran elenco artístico dirigido por Daniel Alcuña Charneca" },
      { title: "El Ayuntamiento de Estepona recibirá a Papá Noel en un Poblado Navideño en la Plaza del Ajedrez", date: "2026-12-21", time: "19:00", age: "Todos los públicos", category: "Fiestas y Tradiciones", price: 0, desc: "La fiesta infantil se celebrará el lunes, 21 de diciembre, desde las 16.00 a las 20.00 horas de la tarde. Acceso libre" },
      { title: "Feria del Libro Antiguo, Cómic y Regalo Cultural", date: "2026-12-27", time: "11:00", age: "Juvenil", category: "Fiestas y Tradiciones", price: 0, desc: "Paseo Marítimo de Estepona (Ayuntamiento de Estepona). Casetas de librerías, firmas de autores locales y talleres de lectura." }
    ]
  },
  "Fuengirola": {
    comarca: "Costa del Sol",
    oficial: { label: "Ayuntamiento de Fuengirola", url: "https://www.fuengirola.es/" },
    eventos: [
      { title: "Encuentros Navideños en los Barrios", date: "2026-12-11", time: "18:00", age: "Mayores +65", category: "Fiestas y Tradiciones", price: 0, desc: "Plazas y barrios de Fuengirola (Ayuntamiento de Fuengirola). Música tradicional, convivencia vecinal y chocolate con churros." },
      { title: "Mercadillo Navideño y Muestra de Artesanía Local", date: "2026-12-12", time: "11:00", age: "Todos los públicos", category: "Fiestas y Tradiciones", price: 0, desc: "Plaza de la Constitución (Ayuntamiento de Fuengirola). Casetas navideñas, artesanía y actuaciones musicales gratuitas." },
      { title: "Ciudad Navidad: Talleres y Poblado Infantil", date: "2026-12-13", time: "11:00", age: "Infantil y Familiar", category: "Talleres y Cultura", price: 0, desc: "Plaza Pedro Cuevas (Ayuntamiento de Fuengirola). Poblado navideño con talleres infantiles y animación familiar." },
      { title: "El pabellón Juanito acogerá este domingo la VI Gala de Artes Marciales ‘Pedro Cuevas-Dojo Shorei-Kan’ a beneficio de Cor", date: "2026-12-14", time: "11:00", age: "Todos los públicos", category: "Talleres y Cultura", price: 5, desc: "La cita, que incluirá exhibiciones de diferentes clubes Dojo, comenzará a las 11:00 horas y la entrada tendrá un precio/donativo de 5 euros 14/12/2026 – El" },
      { title: "La Pastoral Santa Fe de Los Boliches llevará este sábado los sonidos de la Navidad al parque Europa de Torreblanca", date: "2026-12-14", time: "12:00", age: "Todos los públicos", category: "Música y Flamenco", price: 0, desc: "La cita comenzará a las 12:00 horas e incluirá degustación de chocolate y churros 14/12/2026 – El parque Europa de Torreblanca acogerá este sábado, 19 de" },
      { title: "El Ayuntamiento de Fuengirola lleva la Navidad a Los Pacos con actividades para toda la familia", date: "2026-12-16", time: "19:00", age: "Todos los públicos", category: "Música y Flamenco", price: 0, desc: "La plaza Suomi acogerá mañana, 16 de diciembre, una merienda navideña amenizada por la Pastoral Santa Fe de Los Boliches. Los parques de San Álvaro, Las" },
      { title: "Concierto 'De Cádiz a Buenos Aires' (Guitarra y Violín)", date: "2026-12-18", time: "20:00", age: "Mayores +65", category: "Música y Flamenco", price: 0, desc: "Casa de la Cultura de Fuengirola. Recital de cámara a cargo de Marina Morles y Alfonso Guerrero." },
      { title: "El Área de Tercera Edad organiza meriendas navideñas para los mayores de Fuengirola amenizadas por el Coro de Puebla Luc", date: "2026-12-22", time: "19:00", age: "Todos los públicos", category: "Música y Flamenco", price: 0, desc: "Los encuentros se celebrarán los días 15, 17, 18 y 22 de diciembre en cuatro hoteles de la ciudad. La asistencia es gratuita, previa reserva de" },
      { title: "El Ayuntamiento de Fuengirola invita a los vecinos a la Gran Fogata Navideña el miércoles 23 de diciembre", date: "2026-12-23", time: "20:00", age: "Todos los públicos", category: "Música y Flamenco", price: 0, desc: "La plaza de la Constitución acogerá, a partir de las 20:00 horas, este encuentro, que contará con las actuaciones de la Pastoral Santa Fe de Los" },
      { title: "El Área de Juventud de Fuengirola organiza un taller gratuito de baile K-Pop para jóvenes de entre 10 y 16 años", date: "2026-12-30", time: "10:00", age: "Todos los públicos", category: "Talleres y Cultura", price: 0, desc: "Se celebrará los días 28, 29 y 30 de diciembre en el edificio Colores, en horario de 10:00 a 11:30 horas. Las inscripciones se podrán realizar" },
      { title: "Taller Infantil de Roscón de Reyes y Decoración", date: "2027-01-04", time: "11:30", age: "Infantil y Familiar", category: "Talleres y Cultura", price: 0, desc: "Tenencia de Alcaldía de Los Boliches (Ayuntamiento de Fuengirola). Taller familiar previo a la llegada de Sus Majestades." }
    ]
  },
  "Manilva": {
    comarca: "Costa del Sol",
    oficial: { label: "Ayuntamiento de Manilva", url: "https://www.ayto-manilva.com/" },
    eventos: [
      { title: "Campamento Juvenil de Creación Digital y Cómic", date: "2026-12-26", time: "10:30", age: "Juvenil", category: "Talleres y Cultura", price: 0, desc: "Centro de Interpretación Las Viñas (Ayuntamiento de Manilva). Taller práctico de ilustración digital y narrativa gráfica." },
      { title: "Teatro Familiar de Navidad en el CIVIMA", date: "2026-12-28", time: "18:00", age: "Infantil y Familiar", category: "Teatro y Cuentacuentos", price: 0, desc: "Centro de Interpretación Viñas de Manilva (Ayuntamiento de Manilva). Función teatral gratuita para toda la familia." }
    ]
  },
  "Marbella": {
    comarca: "Costa del Sol",
    oficial: { label: "Cultura · Ayto. de Marbella", url: "https://www.marbella.es/" },
    eventos: [
      { title: "Mercadillo Navideño Artesanal de la Alameda", date: "2026-12-20", time: "11:00", age: "Todos los públicos", category: "Fiestas y Tradiciones", price: 0, desc: "Parque de la Alameda (Ayuntamiento de Marbella). Feria de artesanía local, productos gourmet y actuaciones corales." },
      { title: "Campus Navideño Multideporte y Cultura Juvenil", date: "2026-12-30", time: "09:30", age: "Juvenil", category: "Talleres y Cultura", price: 0, desc: "Palacio de Deportes Elena Benítez, San Pedro Alcántara (Ayuntamiento de Marbella). Talleres de danza urbana, cómic y deporte." },
      { title: "Gran Cabalgata de Reyes Magos de Marbella", date: "2027-01-05", time: "18:00", age: "Infantil y Familiar", category: "Fiestas y Tradiciones", price: 0, desc: "Salida desde Plaza Monseñor Rodríguez Bocanegra por Av. Ricardo Soriano (Ayuntamiento de Marbella)." }
    ]
  },
  "Mijas": {
    comarca: "Costa del Sol",
    oficial: { label: "Ayuntamiento de Mijas", url: "https://www.mijas.es/" },
    eventos: [
      { title: "Mercadillo Navideño de Mijas Pueblo", date: "2026-12-19", time: "11:00", age: "Todos los públicos", category: "Fiestas y Tradiciones", price: 0, desc: "Plaza Virgen de la Peña (Ayuntamiento de Mijas). Casetas navideñas, artesanía andaluza y conciertos corales." },
      { title: "Campus Navideño de Teatro y Expresión Corporal", date: "2026-12-23", time: "09:30", age: "Infantil y Familiar", category: "Talleres y Cultura", price: 0, desc: "Teatro Las Lagunas (Ayuntamiento de Mijas). Talleres de interpretación, juegos teatrales y escenografía para escolares." }
    ]
  },
  "Ojén": {
    comarca: "Costa del Sol",
    oficial: { label: "Ayuntamiento de Ojén", url: "https://www.ojen.es/" },
    eventos: [
      { title: "Tarde de Cuentacuentos y Talleres en la Plaza", date: "2026-12-22", time: "17:00", age: "Infantil y Familiar", category: "Teatro y Cuentacuentos", price: 0, desc: "Plaza de Andalucía (Ayuntamiento de Ojén). Animación infantil, talleres de adornos y merienda." },
      { title: "Feria de Artesanía y Productos de la Sierra", date: "2026-12-28", time: "11:30", age: "Todos los públicos", category: "Fiestas y Tradiciones", price: 0, desc: "Plaza de Andalucía (Ayuntamiento de Ojén). Mercado navideño tradicional con degustación de productos locales." }
    ]
  },
  "Torremolinos": {
    comarca: "Costa del Sol",
    oficial: { label: "Ayuntamiento de Torremolinos", url: "https://www.torremolinos.es/" },
    eventos: [
      { title: "El arte y la voz de Estrella Morente llenarán de espíritu navideño Torremolinos con su espectáculo ‘Calle del aire y vil", date: "2026-12-11", time: "19:00", age: "Todos los públicos", category: "Música y Flamenco", price: 0, desc: "La cantaora granadina actuará el viernes 11 de diciembre en la Plaza Federico García Lorca Torremolinos, 9 de diciembre 2026.- El arte flamenco de Estrella Morente llenará de espíritu navideño Torremolinos con su espectá" },
      { title: "Ritmo a Caballo: Espectáculo Ecuestre y Flamenco", date: "2026-12-16", time: "17:45", age: "Todos los públicos", category: "Música y Flamenco", price: 15, desc: "Club Hípico El Ranchito (Torremolinos). Exhibición de doma clásica y alta escuela española acompañada de baile flamenco." },
      { title: "Gala Teatral Benéfica de Navidad 'Cuento de Invierno'", date: "2026-12-19", time: "19:30", age: "Todos los públicos", category: "Teatro y Cuentacuentos", price: 0, desc: "Auditorio Municipal Príncipe de Asturias (Ayuntamiento de Torremolinos). Representación teatral navideña con entrada libre." },
      { title: "Poblado Navideño y Talleres Infantiles en Plaza Costa del Sol", date: "2026-12-27", time: "11:30", age: "Infantil y Familiar", category: "Talleres y Cultura", price: 0, desc: "Plaza Costa del Sol (Ayuntamiento de Torremolinos). Talleres creativos, animación navideña y buzón real para familias." },
      { title: "Espectáculo Infantil 'La Fábrica de los Deseos'", date: "2027-01-04", time: "17:30", age: "Infantil y Familiar", category: "Teatro y Cuentacuentos", price: 0, desc: "Plaza Costa del Sol (Ayuntamiento de Torremolinos). Teatro musical familiar previo a la noche de Reyes." },
      { title: "Gran Cabalgata de Reyes Magos de Torremolinos", date: "2027-01-05", time: "17:00", age: "Infantil y Familiar", category: "Fiestas y Tradiciones", price: 0, desc: "Salida desde Plaza Blas Infante recorriendo el centro urbano hasta Plaza Costa del Sol (Ayuntamiento de Torremolinos)." }
    ]
  }
};
