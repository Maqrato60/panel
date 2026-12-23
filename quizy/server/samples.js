// Gotowe quizy, w które można zagrać bez konta. Pierwsza odpowiedź w zapisie jest prawidłowa,
// kolejność na ekranie ustala `at` (pozycja prawidłowej odpowiedzi).
const q = (text, at, right, ...wrong) => {
  const answers = wrong.map((t) => ({ text: t, correct: false }));
  answers.splice(at, 0, { text: right, correct: true });
  return { text, time: 20, answers };
};

export const SAMPLES = [
  {
    id: 'przyklad-kosmos', title: 'Kosmos dla każdego',
    questions: [
      q('Która planeta jest największa w Układzie Słonecznym?', 2, 'Jowisz', 'Saturn', 'Neptun', 'Ziemia'),
      q('Kto pierwszy stanął na Księżycu?', 0, 'Neil Armstrong', 'Buzz Aldrin', 'Jurij Gagarin', 'Michael Collins'),
      q('Czym jest Słońce?', 3, 'Gwiazdą', 'Planetą', 'Kometą', 'Księżycem'),
      q('Która planeta krąży najbliżej Słońca?', 1, 'Merkury', 'Wenus', 'Mars', 'Ziemia'),
      q('Ile mniej więcej leci do nas światło ze Słońca?', 2, '8 minut', '8 sekund', '8 godzin', '8 dni'),
      q('Kto był pierwszym Polakiem w kosmosie?', 0, 'Mirosław Hermaszewski', 'Mikołaj Kopernik', 'Aleksander Wolszczan', 'Jan Heweliusz'),
      q('Dlaczego Mars jest czerwony?', 1, 'Przez tlenki żelaza', 'Przez lawę', 'Przez rośliny', 'Bo jest rozgrzany'),
      q('Na Wenus jest goręcej niż na Merkurym.', 0, 'Prawda', 'Fałsz'),
    ],
  },
  {
    id: 'przyklad-polska', title: 'Polska: co wiesz?',
    questions: [
      q('Jak nazywa się najwyższy szczyt Polski?', 1, 'Rysy', 'Giewont', 'Śnieżka', 'Babia Góra'),
      q('Które miasto było stolicą przed Warszawą?', 3, 'Kraków', 'Poznań', 'Gdańsk', 'Lublin'),
      q('Która rzeka jest w Polsce najdłuższa?', 0, 'Wisła', 'Odra', 'Warta', 'Bug'),
      q('W którym roku Polska weszła do Unii Europejskiej?', 2, '2004', '1999', '2001', '2007'),
      q('Kto napisał „Pana Tadeusza”?', 1, 'Adam Mickiewicz', 'Juliusz Słowacki', 'Henryk Sienkiewicz', 'Bolesław Prus'),
      q('Jakie zwierzę jest symbolem Białowieży?', 3, 'Żubr', 'Bocian', 'Wilk', 'Ryś'),
      q('Ile województw ma Polska?', 0, '16', '14', '17', '49'),
      q('Toruń słynie z pierników.', 0, 'Prawda', 'Fałsz'),
    ],
  },
  {
    id: 'przyklad-zwierzaki', title: 'Dziwne zwierzaki',
    questions: [
      q('Ile serc ma ośmiornica?', 2, 'Trzy', 'Jedno', 'Dwa', 'Osiem'),
      q('Które zwierzę biega najszybciej?', 0, 'Gepard', 'Lew', 'Antylopa', 'Koń'),
      q('Który ssak naprawdę potrafi latać?', 3, 'Nietoperz', 'Lotopałanka', 'Polatucha', 'Lemur'),
      q('Jaki kształt mają kupy wombata?', 1, 'Kostki', 'Kulki', 'Spirale', 'Gwiazdki'),
      q('Ile nóg ma pająk?', 0, 'Osiem', 'Sześć', 'Dziesięć', 'Dwanaście'),
      q('Kto wysiaduje jajo u pingwinów cesarskich?', 2, 'Samiec', 'Samica', 'Całe stado na zmianę', 'Nikt'),
      q('Jaki kolor ma skóra niedźwiedzia polarnego?', 1, 'Czarny', 'Biały', 'Różowy', 'Szary'),
      q('Delfin to ryba.', 1, 'Fałsz', 'Prawda'),
    ],
  },
];
