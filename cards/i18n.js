// Idioma das telas fora da Central (Casa, energia, tempo, câmera, pausa, protetor). A escolha é a do botão
// "Idioma / language" da Central (localStorage 'hubpref', o mesmo app). Aparelho que nunca abriu a Central = português.
const PT = (() => {
  let l = new URLSearchParams(location.search).get('lang');
  if (!l) try { const p = JSON.parse(localStorage.getItem('hubpref') || 'null'); l = !p ? 'pt' : p.lang && p.lang !== 'auto' ? p.lang : navigator.language; } catch (e) {}
  return /^pt/i.test(l || 'pt');
})();
const LOC = PT ? 'pt-BR' : 'en-US';
const TX = (pt, en) => PT ? pt : en;
const NAMES = /*__NAMES__*/{};   // house.json → names_en: nomes de cômodos e aparelhos em inglês
const NM = s => PT || s == null ? s : NAMES[s] || NAMES[Object.keys(NAMES).find(k => k.toUpperCase() === s)]?.toUpperCase() || s;
const dec = s => PT ? String(s).replace('.', ',') : String(s);   // vírgula decimal só em português
const DAY = i => TX(['DOM', 'SEG', 'TER', 'QUA', 'QUI', 'SEX', 'SÁB'], ['SUN', 'MON', 'TUE', 'WED', 'THU', 'FRI', 'SAT'])[i];
const CONDS = TX({rainy: 'CHUVA', pouring: 'TEMPORAL', cloudy: 'NUBLADO', partlycloudy: 'PARCIALMENTE NUBLADO', sunny: 'SOL', 'clear-night': 'CÉU LIMPO',
  fog: 'NEBLINA', windy: 'VENTO', 'windy-variant': 'VENTO', lightning: 'RAIOS', 'lightning-rainy': 'TEMPESTADE', snowy: 'NEVE', hail: 'GRANIZO', exceptional: 'ESTRANHO'},
  {rainy: 'RAIN', pouring: 'DOWNPOUR', cloudy: 'CLOUDY', partlycloudy: 'PARTLY CLOUDY', sunny: 'SUNNY', 'clear-night': 'CLEAR SKY',
  fog: 'FOG', windy: 'WINDY', 'windy-variant': 'WINDY', lightning: 'LIGHTNING', 'lightning-rainy': 'THUNDERSTORM', snowy: 'SNOW', hail: 'HAIL', exceptional: 'STRANGE'});
document.documentElement.lang = PT ? 'pt-BR' : 'en';
// textos fixos do HTML: <span data-en="...">português</span>
document.addEventListener('DOMContentLoaded', () => { if (!PT) document.querySelectorAll('[data-en]').forEach(e => e.innerHTML = e.dataset.en); });
