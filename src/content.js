// Built-in exercise bank, used when no API key is set (with a key, Claude generates fresh exercises).
// Each item: [text in target language, Hebrew translation]

export const LANGUAGES = {
  en: { name: 'אנגלית', flag: '🇬🇧', locales: ['en-US', 'en-GB', 'en-AU'] },
  es: { name: 'ספרדית', flag: '🇪🇸', locales: ['es-ES', 'es-MX', 'es-US'] },
};

export const LEVELS = [
  { id: 1, name: 'מתחיל', desc: 'מילים בודדות', en: 'beginner (A1): single common words' },
  { id: 2, name: 'בסיסי', desc: 'צירופים קצרים', en: 'elementary (A2): short everyday phrases of 2-5 words' },
  { id: 3, name: 'בינוני', desc: 'משפטים', en: 'intermediate (B1-B2): full everyday sentences of 6-12 words' },
  { id: 4, name: 'מתקדם', desc: 'משפטים מורכבים', en: 'advanced (C1): complex sentences of 12-25 words with advanced grammar and idioms' },
];

export const TOPICS = [
  { id: 'greetings', name: 'ברכות והיכרות', icon: '👋', en: 'greetings and introductions' },
  { id: 'food', name: 'אוכל ומסעדות', icon: '🍽️', en: 'food and restaurants' },
  { id: 'travel', name: 'טיולים ותחבורה', icon: '✈️', en: 'travel and transportation' },
  { id: 'family', name: 'משפחה וחברים', icon: '👨‍👩‍👧', en: 'family and friends' },
  { id: 'shopping', name: 'קניות', icon: '🛍️', en: 'shopping' },
  { id: 'work', name: 'עבודה ולימודים', icon: '💼', en: 'work and studies' },
  { id: 'health', name: 'בריאות', icon: '🩺', en: 'health and the body' },
  { id: 'hobbies', name: 'תחביבים ופנאי', icon: '🎸', en: 'hobbies and leisure' },
  { id: 'weather', name: 'מזג אוויר וטבע', icon: '🌦️', en: 'weather and nature', aiOnly: true },
  { id: 'home', name: 'בית ושגרה', icon: '🏠', en: 'home and daily routine', aiOnly: true },
  { id: 'tech', name: 'טכנולוגיה', icon: '💻', en: 'technology and the internet', aiOnly: true },
  { id: 'culture', name: 'תרבות ואמנות', icon: '🎭', en: 'culture, art and holidays', aiOnly: true },
  { id: 'custom', name: 'נושא משלי…', icon: '✏️', en: '', aiOnly: true },
];

export const BANK = {
  greetings: {
    1: {
      en: [['Hello', 'שלום'], ['Goodbye', 'להתראות'], ['Thank you', 'תודה']],
      es: [['Hola', 'שלום'], ['Adiós', 'להתראות'], ['Gracias', 'תודה']],
    },
    2: {
      en: [['Nice to meet you', 'נעים להכיר'], ['How are you?', 'מה שלומך?'], ['See you tomorrow', 'נתראה מחר']],
      es: [['Mucho gusto', 'נעים להכיר'], ['¿Cómo estás?', 'מה שלומך?'], ['Hasta mañana', 'נתראה מחר']],
    },
    3: {
      en: [['My name is Dana and I live in Tel Aviv.', 'שמי דנה ואני גרה בתל אביב.'], ['Where are you from originally?', 'מאיפה אתה במקור?'], ['It was a pleasure talking with you.', 'היה תענוג לדבר איתך.']],
      es: [['Me llamo Dana y vivo en Tel Aviv.', 'שמי דנה ואני גרה בתל אביב.'], ['¿De dónde eres originalmente?', 'מאיפה אתה במקור?'], ['Fue un placer hablar contigo.', 'היה תענוג לדבר איתך.']],
    },
    4: {
      en: [
        ["I'd like to introduce you to a colleague who has been working with us for years.", 'אני רוצה להכיר לך עמית שעובד איתנו כבר שנים.'],
        ['If I had known you were coming, I would have prepared something special.', 'אילו ידעתי שאתה מגיע, הייתי מכין משהו מיוחד.'],
        ["Despite the distance, we've managed to stay in touch throughout the years.", 'למרות המרחק, הצלחנו לשמור על קשר לאורך השנים.'],
      ],
      es: [
        ['Me gustaría presentarte a un colega que lleva años trabajando con nosotros.', 'אני רוצה להכיר לך עמית שעובד איתנו כבר שנים.'],
        ['Si hubiera sabido que venías, habría preparado algo especial.', 'אילו ידעתי שאתה מגיע, הייתי מכין משהו מיוחד.'],
        ['A pesar de la distancia, hemos logrado mantenernos en contacto a lo largo de los años.', 'למרות המרחק, הצלחנו לשמור על קשר לאורך השנים.'],
      ],
    },
  },
  food: {
    1: {
      en: [['Apple', 'תפוח'], ['Bread', 'לחם'], ['Water', 'מים']],
      es: [['Manzana', 'תפוח'], ['Pan', 'לחם'], ['Agua', 'מים']],
    },
    2: {
      en: [['A cup of coffee', 'כוס קפה'], ['The bill, please', 'החשבון, בבקשה'], ["I'm hungry", 'אני רעב']],
      es: [['Una taza de café', 'כוס קפה'], ['La cuenta, por favor', 'החשבון, בבקשה'], ['Tengo hambre', 'אני רעב']],
    },
    3: {
      en: [['Could I see the menu, please?', 'אפשר לראות את התפריט, בבקשה?'], ['I would like a table for two people.', 'הייתי רוצה שולחן לשני אנשים.'], ['This soup is delicious but a little spicy.', 'המרק הזה טעים אבל קצת חריף.']],
      es: [['¿Podría ver el menú, por favor?', 'אפשר לראות את התפריט, בבקשה?'], ['Quisiera una mesa para dos personas.', 'הייתי רוצה שולחן לשני אנשים.'], ['Esta sopa está deliciosa pero un poco picante.', 'המרק הזה טעים אבל קצת חריף.']],
    },
    4: {
      en: [
        ["I'm allergic to nuts, so could you tell me which dishes are safe for me?", 'אני אלרגי לאגוזים, אז תוכל להגיד לי אילו מנות בטוחות בשבילי?'],
        ['The chef recommended a seasonal dish prepared with locally grown vegetables.', 'השף המליץ על מנה עונתית שהוכנה מירקות שגדלו באזור.'],
        ['We should have booked in advance, since the restaurant is always crowded on weekends.', 'היינו צריכים להזמין מראש, כי המסעדה תמיד מלאה בסופי שבוע.'],
      ],
      es: [
        ['Soy alérgico a los frutos secos, ¿podría decirme qué platos son seguros para mí?', 'אני אלרגי לאגוזים, אז תוכל להגיד לי אילו מנות בטוחות בשבילי?'],
        ['El chef recomendó un plato de temporada preparado con verduras cultivadas en la zona.', 'השף המליץ על מנה עונתית שהוכנה מירקות שגדלו באזור.'],
        ['Deberíamos haber reservado con antelación, ya que el restaurante siempre está lleno los fines de semana.', 'היינו צריכים להזמין מראש, כי המסעדה תמיד מלאה בסופי שבוע.'],
      ],
    },
  },
  travel: {
    1: {
      en: [['Airport', 'שדה תעופה'], ['Ticket', 'כרטיס'], ['Hotel', 'מלון']],
      es: [['Aeropuerto', 'שדה תעופה'], ['Billete', 'כרטיס'], ['Hotel', 'מלון']],
    },
    2: {
      en: [['Where is the station?', 'איפה התחנה?'], ['A map of the city', 'מפה של העיר'], ['Turn left', 'פנה שמאלה']],
      es: [['¿Dónde está la estación?', 'איפה התחנה?'], ['Un mapa de la ciudad', 'מפה של העיר'], ['Gire a la izquierda', 'פנה שמאלה']],
    },
    3: {
      en: [['What time does the next train leave?', 'באיזו שעה יוצאת הרכבת הבאה?'], ['I have a reservation under the name Cohen.', 'יש לי הזמנה על שם כהן.'], ['How long does it take to get to the beach?', 'כמה זמן לוקח להגיע לחוף?']],
      es: [['¿A qué hora sale el próximo tren?', 'באיזו שעה יוצאת הרכבת הבאה?'], ['Tengo una reserva a nombre de Cohen.', 'יש לי הזמנה על שם כהן.'], ['¿Cuánto tiempo se tarda en llegar a la playa?', 'כמה זמן לוקח להגיע לחוף?']],
    },
    4: {
      en: [
        ['Our flight was delayed, so we missed the connection and had to spend the night at the airport.', 'הטיסה שלנו התעכבה, אז פספסנו את הטיסה המחברת ונאלצנו לבלות את הלילה בשדה התעופה.'],
        ["I'd recommend exploring the old town on foot rather than taking a tour bus.", 'הייתי ממליץ לסייר בעיר העתיקה ברגל ולא באוטובוס תיירים.'],
        ['Before traveling abroad, make sure your passport is valid for at least six months.', 'לפני נסיעה לחו״ל, ודא שהדרכון שלך בתוקף לפחות שישה חודשים.'],
      ],
      es: [
        ['Nuestro vuelo se retrasó, así que perdimos la conexión y tuvimos que pasar la noche en el aeropuerto.', 'הטיסה שלנו התעכבה, אז פספסנו את הטיסה המחברת ונאלצנו לבלות את הלילה בשדה התעופה.'],
        ['Recomendaría recorrer el casco antiguo a pie en lugar de tomar un autobús turístico.', 'הייתי ממליץ לסייר בעיר העתיקה ברגל ולא באוטובוס תיירים.'],
        ['Antes de viajar al extranjero, asegúrate de que tu pasaporte sea válido por al menos seis meses.', 'לפני נסיעה לחו״ל, ודא שהדרכון שלך בתוקף לפחות שישה חודשים.'],
      ],
    },
  },
  family: {
    1: {
      en: [['Mother', 'אמא'], ['Brother', 'אח'], ['Friend', 'חבר']],
      es: [['Madre', 'אמא'], ['Hermano', 'אח'], ['Amigo', 'חבר']],
    },
    2: {
      en: [['My little sister', 'אחותי הקטנה'], ['We are a big family', 'אנחנו משפחה גדולה'], ['My best friend', 'החבר הכי טוב שלי']],
      es: [['Mi hermana pequeña', 'אחותי הקטנה'], ['Somos una familia grande', 'אנחנו משפחה גדולה'], ['Mi mejor amigo', 'החבר הכי טוב שלי']],
    },
    3: {
      en: [['My grandparents live in a small village near the sea.', 'סבא וסבתא שלי גרים בכפר קטן ליד הים.'], ['We usually eat dinner together on Friday evenings.', 'אנחנו בדרך כלל אוכלים ארוחת ערב יחד בימי שישי בערב.'], ['My cousin is getting married next month.', 'בן הדוד שלי מתחתן בחודש הבא.']],
      es: [['Mis abuelos viven en un pueblo pequeño cerca del mar.', 'סבא וסבתא שלי גרים בכפר קטן ליד הים.'], ['Normalmente cenamos juntos los viernes por la noche.', 'אנחנו בדרך כלל אוכלים ארוחת ערב יחד בימי שישי בערב.'], ['Mi primo se casa el mes que viene.', 'בן הדוד שלי מתחתן בחודש הבא.']],
    },
    4: {
      en: [
        ['Growing up with three siblings taught me how to share and compromise.', 'לגדול עם שלושה אחים לימד אותי לחלוק ולהתפשר.'],
        ['Although we live in different countries, we talk on the phone almost every day.', 'למרות שאנחנו גרים במדינות שונות, אנחנו מדברים בטלפון כמעט כל יום.'],
        ["My grandmother's stories about her childhood have always fascinated me.", 'הסיפורים של סבתא שלי על ילדותה תמיד ריתקו אותי.'],
      ],
      es: [
        ['Crecer con tres hermanos me enseñó a compartir y a llegar a acuerdos.', 'לגדול עם שלושה אחים לימד אותי לחלוק ולהתפשר.'],
        ['Aunque vivimos en países diferentes, hablamos por teléfono casi todos los días.', 'למרות שאנחנו גרים במדינות שונות, אנחנו מדברים בטלפון כמעט כל יום.'],
        ['Las historias de mi abuela sobre su infancia siempre me han fascinado.', 'הסיפורים של סבתא שלי על ילדותה תמיד ריתקו אותי.'],
      ],
    },
  },
  shopping: {
    1: {
      en: [['Shirt', 'חולצה'], ['Money', 'כסף'], ['Shoes', 'נעליים']],
      es: [['Camisa', 'חולצה'], ['Dinero', 'כסף'], ['Zapatos', 'נעליים']],
    },
    2: {
      en: [['How much is it?', 'כמה זה עולה?'], ['Too expensive', 'יקר מדי'], ['A bigger size', 'מידה גדולה יותר']],
      es: [['¿Cuánto cuesta?', 'כמה זה עולה?'], ['Demasiado caro', 'יקר מדי'], ['Una talla más grande', 'מידה גדולה יותר']],
    },
    3: {
      en: [['Can I pay by credit card?', 'אפשר לשלם בכרטיס אשראי?'], ["I'm looking for a blue jacket for winter.", 'אני מחפש מעיל כחול לחורף.'], ['Do you have this in a smaller size?', 'יש לכם את זה במידה קטנה יותר?']],
      es: [['¿Puedo pagar con tarjeta de crédito?', 'אפשר לשלם בכרטיס אשראי?'], ['Busco una chaqueta azul para el invierno.', 'אני מחפש מעיל כחול לחורף.'], ['¿Tiene esto en una talla más pequeña?', 'יש לכם את זה במידה קטנה יותר?']],
    },
    4: {
      en: [
        ["I'd like to return this item because it doesn't fit, and I still have the receipt.", 'הייתי רוצה להחזיר את הפריט הזה כי הוא לא מתאים, ועדיין יש לי את הקבלה.'],
        ["Prices have risen so much that I've started comparing stores before buying anything.", 'המחירים עלו כל כך שהתחלתי להשוות בין חנויות לפני שאני קונה משהו.'],
        ["The salesperson convinced me to buy the more expensive model, but I don't regret it.", 'המוכר שכנע אותי לקנות את הדגם היקר יותר, אבל אני לא מתחרט.'],
      ],
      es: [
        ['Quisiera devolver este artículo porque no me queda bien, y todavía tengo el recibo.', 'הייתי רוצה להחזיר את הפריט הזה כי הוא לא מתאים, ועדיין יש לי את הקבלה.'],
        ['Los precios han subido tanto que he empezado a comparar tiendas antes de comprar nada.', 'המחירים עלו כל כך שהתחלתי להשוות בין חנויות לפני שאני קונה משהו.'],
        ['El vendedor me convenció de comprar el modelo más caro, pero no me arrepiento.', 'המוכר שכנע אותי לקנות את הדגם היקר יותר, אבל אני לא מתחרט.'],
      ],
    },
  },
  work: {
    1: {
      en: [['Office', 'משרד'], ['Teacher', 'מורה'], ['Computer', 'מחשב']],
      es: [['Oficina', 'משרד'], ['Profesor', 'מורה'], ['Computadora', 'מחשב']],
    },
    2: {
      en: [['A busy day', 'יום עמוס'], ['I work from home', 'אני עובד מהבית'], ['The meeting starts now', 'הפגישה מתחילה עכשיו']],
      es: [['Un día ocupado', 'יום עמוס'], ['Trabajo desde casa', 'אני עובד מהבית'], ['La reunión empieza ahora', 'הפגישה מתחילה עכשיו']],
    },
    3: {
      en: [['I have been working at this company for five years.', 'אני עובד בחברה הזאת כבר חמש שנים.'], ['Could you send me the report by tomorrow morning?', 'תוכל לשלוח לי את הדוח עד מחר בבוקר?'], ["I'm studying engineering at the university.", 'אני לומד הנדסה באוניברסיטה.']],
      es: [['Llevo cinco años trabajando en esta empresa.', 'אני עובד בחברה הזאת כבר חמש שנים.'], ['¿Podrías enviarme el informe para mañana por la mañana?', 'תוכל לשלוח לי את הדוח עד מחר בבוקר?'], ['Estudio ingeniería en la universidad.', 'אני לומד הנדסה באוניברסיטה.']],
    },
    4: {
      en: [
        ['I believe my experience in project management makes me a strong candidate for this position.', 'אני מאמין שהניסיון שלי בניהול פרויקטים הופך אותי למועמד חזק לתפקיד הזה.'],
        ["If we don't meet the deadline, the client may decide to cancel the contract.", 'אם לא נעמוד בלוח הזמנים, הלקוח עלול להחליט לבטל את החוזה.'],
        ['Working remotely requires discipline, clear communication, and good time management.', 'עבודה מרחוק דורשת משמעת, תקשורת ברורה וניהול זמן טוב.'],
      ],
      es: [
        ['Creo que mi experiencia en gestión de proyectos me convierte en un candidato sólido para este puesto.', 'אני מאמין שהניסיון שלי בניהול פרויקטים הופך אותי למועמד חזק לתפקיד הזה.'],
        ['Si no cumplimos el plazo, el cliente podría decidir cancelar el contrato.', 'אם לא נעמוד בלוח הזמנים, הלקוח עלול להחליט לבטל את החוזה.'],
        ['Trabajar a distancia requiere disciplina, comunicación clara y una buena gestión del tiempo.', 'עבודה מרחוק דורשת משמעת, תקשורת ברורה וניהול זמן טוב.'],
      ],
    },
  },
  health: {
    1: {
      en: [['Doctor', 'רופא'], ['Head', 'ראש'], ['Medicine', 'תרופה']],
      es: [['Médico', 'רופא'], ['Cabeza', 'ראש'], ['Medicina', 'תרופה']],
    },
    2: {
      en: [['I feel sick', 'אני מרגיש חולה'], ['My back hurts', 'כואב לי הגב'], ['Call a doctor', 'תקראו לרופא']],
      es: [['Me siento mal', 'אני מרגיש חולה'], ['Me duele la espalda', 'כואב לי הגב'], ['Llame a un médico', 'תקראו לרופא']],
    },
    3: {
      en: [["I've had a sore throat since yesterday.", 'יש לי כאב גרון מאתמול.'], ['How many times a day should I take this pill?', 'כמה פעמים ביום אני צריך לקחת את הכדור הזה?'], ['I try to walk for thirty minutes every day.', 'אני משתדל ללכת שלושים דקות כל יום.']],
      es: [['Me duele la garganta desde ayer.', 'יש לי כאב גרון מאתמול.'], ['¿Cuántas veces al día debo tomar esta pastilla?', 'כמה פעמים ביום אני צריך לקחת את הכדור הזה?'], ['Intento caminar treinta minutos todos los días.', 'אני משתדל ללכת שלושים דקות כל יום.']],
    },
    4: {
      en: [
        ['The doctor advised me to reduce stress and get at least seven hours of sleep.', 'הרופא המליץ לי להפחית מתח ולישון לפחות שבע שעות.'],
        ['If the symptoms persist for more than three days, you should make an appointment.', 'אם התסמינים נמשכים יותר משלושה ימים, כדאי לקבוע תור.'],
        ['Regular exercise not only strengthens the body but also improves your mood.', 'פעילות גופנית סדירה לא רק מחזקת את הגוף אלא גם משפרת את מצב הרוח.'],
      ],
      es: [
        ['El médico me aconsejó reducir el estrés y dormir al menos siete horas.', 'הרופא המליץ לי להפחית מתח ולישון לפחות שבע שעות.'],
        ['Si los síntomas persisten más de tres días, deberías pedir una cita.', 'אם התסמינים נמשכים יותר משלושה ימים, כדאי לקבוע תור.'],
        ['El ejercicio regular no solo fortalece el cuerpo, sino que también mejora el estado de ánimo.', 'פעילות גופנית סדירה לא רק מחזקת את הגוף אלא גם משפרת את מצב הרוח.'],
      ],
    },
  },
  hobbies: {
    1: {
      en: [['Music', 'מוזיקה'], ['Book', 'ספר'], ['Soccer', 'כדורגל']],
      es: [['Música', 'מוזיקה'], ['Libro', 'ספר'], ['Fútbol', 'כדורגל']],
    },
    2: {
      en: [['I like to read', 'אני אוהב לקרוא'], ['Playing the guitar', 'לנגן בגיטרה'], ['A good movie', 'סרט טוב']],
      es: [['Me gusta leer', 'אני אוהב לקרוא'], ['Tocar la guitarra', 'לנגן בגיטרה'], ['Una buena película', 'סרט טוב']],
    },
    3: {
      en: [['On weekends I like to go hiking with my friends.', 'בסופי שבוע אני אוהב לצאת לטיולים רגליים עם החברים שלי.'], ['Have you seen the new movie everyone is talking about?', 'ראית את הסרט החדש שכולם מדברים עליו?'], ['I started learning to paint last year.', 'התחלתי ללמוד לצייר בשנה שעברה.']],
      es: [['Los fines de semana me gusta hacer senderismo con mis amigos.', 'בסופי שבוע אני אוהב לצאת לטיולים רגליים עם החברים שלי.'], ['¿Has visto la nueva película de la que todos hablan?', 'ראית את הסרט החדש שכולם מדברים עליו?'], ['Empecé a aprender a pintar el año pasado.', 'התחלתי ללמוד לצייר בשנה שעברה.']],
    },
    4: {
      en: [
        ['Photography has changed the way I look at ordinary things in everyday life.', 'הצילום שינה את הדרך שבה אני מסתכל על דברים רגילים בחיי היומיום.'],
        ['I wish I had more free time to practice the piano, as I used to when I was younger.', 'הלוואי שהיה לי יותר זמן פנוי להתאמן בפסנתר, כמו שנהגתי כשהייתי צעיר יותר.'],
        ['Joining a local running club motivated me to train consistently and set new goals.', 'ההצטרפות למועדון ריצה מקומי הניעה אותי להתאמן בעקביות ולהציב מטרות חדשות.'],
      ],
      es: [
        ['La fotografía ha cambiado mi forma de ver las cosas comunes de la vida cotidiana.', 'הצילום שינה את הדרך שבה אני מסתכל על דברים רגילים בחיי היומיום.'],
        ['Ojalá tuviera más tiempo libre para practicar el piano, como solía hacerlo cuando era más joven.', 'הלוואי שהיה לי יותר זמן פנוי להתאמן בפסנתר, כמו שנהגתי כשהייתי צעיר יותר.'],
        ['Unirme a un club de corredores local me motivó a entrenar con constancia y a fijarme nuevas metas.', 'ההצטרפות למועדון ריצה מקומי הניעה אותי להתאמן בעקביות ולהציב מטרות חדשות.'],
      ],
    },
  },
};

export function bankItems(topic, level, lang) {
  const items = BANK[topic]?.[level]?.[lang] || [];
  return items.map(([text, he]) => ({ text, translation_he: he, tip_he: '' }));
}
