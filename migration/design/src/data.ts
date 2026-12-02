import type { AnimalName } from "./animals";

export const BASE = "https://r2force.github.io/csdbf16";

export const NAV = [
  { label: "Главная", href: "#top" },
  { label: "Новости", href: "#news" },
  { label: "О работе", href: "#work" },
  { label: "Павлов родник", href: `${BASE}/pavlov-spring/`, external: true },
  { label: "Контакты", href: "#contacts" },
  { label: "Коллегам", href: `${BASE}/for-colleagues/`, external: true },
];

export type Path = { title: string; text: string; href: string; animal: AnimalName; color: string };
export const PATHS: Path[] = [
  { title: "Электронный каталог", text: "Найди любимую книгу", href: "http://csdb.ufanet.ru/component/option,com%5Fwrapper/Itemid,235/", animal: "cat", color: "bg-sky" },
  { title: "Запрос книги", text: "Хочу вот такую!", href: "https://forms.yandex.ru/u/68cb943b49363926fd5c2e25/", animal: "bunny", color: "bg-bubble" },
  { title: "Пушкинская карта", text: "Культура для подростков", href: `${BASE}/work/pushkin-card/`, animal: "owl", color: "bg-lilac" },
  { title: "Досуг Шакши", text: "Куда пойти всей семьёй", href: `${BASE}/work/shaksha-leisure/`, animal: "squirrel", color: "bg-mint" },
  { title: "Мы — модельная библиотека", text: "Как у нас всё устроено", href: `${BASE}/work/model-library/`, animal: "fox", color: "bg-sun" },
  { title: "Павлов родник", text: "Наш родной уголок", href: `${BASE}/pavlov-spring/`, animal: "hedgehog", color: "bg-coral" },
];

export type NewsTag = "books" | "nature" | "region" | "summer" | "safety";
export const TAGS: { id: NewsTag | "all"; label: string }[] = [
  { id: "all", label: "Всё подряд" },
  { id: "books", label: "📚 Книги и авторы" },
  { id: "nature", label: "🌲 Природа и зверята" },
  { id: "region", label: "🏔️ Родной край" },
  { id: "summer", label: "☀️ Лето" },
  { id: "safety", label: "🛡️ Права и безопасность" },
];

export type NewsItem = { id: number; title: string; tag: NewsTag; animal: AnimalName; color: string };
export const NEWS: NewsItem[] = [
  { id: 276, title: "О правах, которые стоит знать", tag: "safety", animal: "owl", color: "bg-lilac/40" },
  { id: 275, title: "Его Величество — башкирский танец", tag: "region", animal: "fox", color: "bg-sun/50" },
  { id: 274, title: "Мустай Карим. Птиц выпускаю из своей груди…", tag: "books", animal: "owl", color: "bg-sky/40" },
  { id: 271, title: "«Орнаменты народных костюмов»", tag: "region", animal: "squirrel", color: "bg-mint/40" },
  { id: 272, title: "Любимые места родного края", tag: "region", animal: "cat", color: "bg-bubble/40" },
  { id: 267, title: "Творческая встреча с художником-иллюстратором Ириной Штанько", tag: "books", animal: "cat", color: "bg-sun/50" },
  { id: 253, title: "«Лесное путешествие с Виталием Бианки»", tag: "nature", animal: "squirrel", color: "bg-mint/40" },
  { id: 240, title: "«Синичкин день в библиотеке»", tag: "nature", animal: "hedgehog", color: "bg-sky/40" },
  { id: 238, title: "«Зверята-дошколята»: выставка художницы Ирины Штанько", tag: "nature", animal: "bunny", color: "bg-bubble/40" },
  { id: 98, title: "Контактный зоопарк", tag: "nature", animal: "bunny", color: "bg-lilac/40" },
  { id: 63, title: "«Мотор и дубль: Кот Матроскин в библиотеке»", tag: "books", animal: "cat", color: "bg-sun/50" },
  { id: 251, title: "Летнее мульти-пульти путешествие", tag: "summer", animal: "fox", color: "bg-coral/30" },
  { id: 250, title: "«Летняя двиЖуха»", tag: "summer", animal: "squirrel", color: "bg-mint/40" },
  { id: 249, title: "«Лето и книга», или библиоканикулы", tag: "summer", animal: "hedgehog", color: "bg-sky/40" },
  { id: 269, title: "Библиотека против террора!", tag: "safety", animal: "owl", color: "bg-lilac/40" },
];

export const SERVICES = [
  { icon: "📚", text: "Книги — домой, на целый срок" },
  { icon: "🔓", text: "Открытый доступ к фондам: выбирай сам" },
  { icon: "🎧", text: "Печатные, электронные и аудиовизуальные документы" },
  { icon: "📰", text: "Большой выбор журналов и газет" },
  { icon: "🧭", text: "Помощь и советы библиотекарей" },
  { icon: "✉️", text: "Списки литературы — на твою почту" },
  { icon: "⚖️", text: "Справочно-правовые системы «Гарант» и «Консультант+»" },
  { icon: "🔁", text: "Продлить книгу онлайн" },
  { icon: "🎬", text: "Выставки, буктрейлеры, экскурсии" },
  { icon: "🎉", text: "Праздники, мастер-классы и встречи" },
];

export const AGES = [
  { label: "0+", color: "bg-mint" },
  { label: "6+", color: "bg-sun" },
  { label: "12+", color: "bg-sky" },
  { label: "16+", color: "bg-bubble" },
  { label: "18+", color: "bg-lilac" },
];

export const ADDRESS = "Уфа, ул. Олимпийская, 3а";
export const PHONE = "267-20-44";
export const EMAIL = "ufacsdb@gmail.com";
