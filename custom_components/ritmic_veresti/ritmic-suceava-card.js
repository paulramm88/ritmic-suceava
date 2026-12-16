// Ritmic Suceava • one self-contained dashboard module, loaded by the integration.
const TAG = "ritmic-suceava-card";
const EDITOR = TAG + "-editor";
const TYPES = {
  black: ["Reziduale", "#b2c2d0", "#405263"],
  blue: ["Hârtie și carton", "#79c4ff", "#2375d6"],
  yellow: ["Plastic și metal", "#ffe185", "#e7a325"],
  green: ["Sticlă", "#75e3b2", "#20976e"],
  wet: ["Fracția umedă", "#c7b5f6", "#8067ae"],
};

const dayFormat = new Intl.DateTimeFormat("ro-RO", { weekday: "long", timeZone: "UTC" });
const dateFormat = new Intl.DateTimeFormat("ro-RO", { day: "numeric", month: "long", timeZone: "UTC" });
const shortFormat = new Intl.DateTimeFormat("ro-RO", { day: "numeric", month: "short", timeZone: "UTC" });
const upperFirst = text => text[0].toLocaleUpperCase("ro-RO") + text.slice(1);
function validDay(value) {
  return typeof value === "string" && /^\d{4}-\d{2}-\d{2}$/.test(value) &&
    Number.isFinite(Date.parse(value)) && new Date(value).toISOString().startsWith(value);
}
function routes(hass) {
  return Object.values(hass?.states ?? {}).filter(s =>
    s.entity_id.startsWith("sensor.") && s.attributes.ritmic?.route && s.attributes.ritmic.pickups
  ).sort((a,b) => a.attributes.ritmic.name.localeCompare(b.attributes.ritmic.name, "ro"));
}

function calendarFor(hass, sensor) {
  const registry = hass.entities ?? {};
  const device = registry[sensor]?.device_id;
  if (!device) return undefined;
  return Object.keys(registry).find(id => id.startsWith("calendar.") &&
    registry[id].device_id === device && hass.states[id]);
}

const CALENDAR = '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" aria-hidden="true"><rect x="3" y="5" width="18" height="16" rx="4"/><path d="M7.5 3v4M16.5 3v4M3 10h18M8 14h1m3 0h1m3 0h.1M8 17h1m3 0h1"/></svg>';
const LANDSCAPE = `
<svg class="scene" viewBox="0 0 240 184" aria-hidden="true">
  <defs>
    <radialGradient id="sun"><stop stop-color="#ffe4a3" stop-opacity=".36"/><stop offset="1" stop-color="#ffdc90" stop-opacity="0"/></radialGradient>
    <linearGradient id="hill" x2="0" y2="1"><stop stop-color="#4f9b86"/><stop offset="1" stop-color="#1b5047"/></linearGradient>
    <g id="tree"><path d="M0 0 -7 17 -4 16 -11 29 -6 28 -14 42 13 42 6 28 11 29 4 16 7 17Z"/><path d="M0 38v10" stroke="currentColor" stroke-width="3"/></g>
  </defs>
  <circle cx="158" cy="78" r="77" fill="url(#sun)"/>
  <circle cx="158" cy="78" r="24" fill="#ffdb95"/>
  <g stroke="#d4ecd9" stroke-width="1.5" stroke-linecap="round" fill="none"><path d="M100 58q5-1 8 4 2-6 7-6M119 45q4 0 6 3 2-4 5-4"/></g>
  <path d="M0 136 89 87 108 95 120 86 137 95 159 89 173 94 204 71 240 82V184H0Z" fill="#639d94"/>
  <path d="M0 156 82 106 122 115 148 105 165 108 215 85 240 95V184H0Z" fill="#326e68"/>
  <path d="M0 160Q90 141 148 122T240 115V184H0Z" fill="url(#hill)"/>
  <g fill="#174941" color="#174941"><use href="#tree" transform="translate(207 87) scale(.9)"/><use href="#tree" transform="translate(115 105) scale(.56)"/><use href="#tree" transform="translate(126 110) scale(.45)"/></g>
  <g transform="translate(144 114)">
    <path d="M0 11 14 -4 29 11V26H0Z" fill="#efcb97"/><path d="M29 11H51V26H29Z" fill="#cc9261"/>
    <path d="M-5 12 14 -8H38L56 12H27L14 -2 1 12Z" fill="#173a39"/>
    <path d="M33 -5V-12H38V0Z" fill="#173a39"/>
    <path d="M10 26V13H17V26M34 15H39V21H34ZM43 15H48V21H43Z" fill="#624e41"/>
    <path d="M11 6H16V10H11ZM35 16H38V20H35ZM44 16H47V20H44Z" fill="#fff4b6"/>
  </g>
  <path d="M0 184Q98 109 240 155V184Z" fill="#205948"/>
  <path d="M157 140Q105 146 139 156T112 184H148Q179 171 149 155T162 140Z" fill="#92bb87"/>
  <path d="M20 184Q172 169 240 134V184Z" fill="#103f39"/>
  <g fill="#0b3430" color="#0b3430"><use href="#tree" transform="translate(222 84) scale(1.75)"/><use href="#tree" transform="translate(200 118) scale(1.1)"/><use href="#tree" transform="translate(89 114) scale(1.25)"/><use href="#tree" transform="translate(109 132) scale(.85)"/></g>
</svg>`;

function bin(key) {
  const [,lid,body] = TYPES[key];
  return `<svg viewBox="0 0 40 44" class="bin" aria-hidden="true">
    <g fill="#172832"><rect x="9" y="35" rx="2" width="5" height="6"/><rect x="26" y="35" rx="2" width="5" height="6"/></g>
    <path d="M6 11H34L31 36Q30.8 38 29 38H11Q9 38 9 36Z" fill="${body}"/>
    <path d="M6 11H34L33 17 10 16 12 38H10Z" fill="#081727" opacity=".23"/>
    <path d="M9 8 12 5H28L31 8H34Q36 8 36 10V13H4V10Q4 8 6 8Z" fill="${lid}"/>
    <path d="M8 9H32" stroke="#fff" opacity=".45" stroke-linecap="round"/>
    <path d="M16 20 24 20M14 23H26M16 25 17 32H23L24 25" stroke="#fff" stroke-width="1.6" fill="none" opacity=".92" stroke-linecap="round"/>
  </svg>`;
}

const STYLE = `
  :host{display:block;min-width:0;container-type:inline-size}
  *{box-sizing:border-box}
  ha-card{display:block;overflow:hidden;border-radius:24px;color:var(--primary-text-color,#182924);
    background:var(--ha-card-background,var(--card-background-color,#fff));font-family:var(--primary-font-family,system-ui,sans-serif);
    border:1px solid rgba(123,158,142,.23);box-shadow:0 10px 24px #07272012}
  .hero{position:relative;isolation:isolate;overflow:hidden;background:linear-gradient(115deg,#102f2c 20%,#23564d 68%,#57857d);color:#fff;padding:18px 20px 21px}
  .hero:after{content:"";position:absolute;inset:0;background:linear-gradient(90deg,#102f2c 0%,#102f2c99 37%,transparent 73%);z-index:-1}
  .scene{position:absolute;height:100%;right:0;bottom:0;z-index:-2;
    mask-image:linear-gradient(90deg,transparent,#000 43%)}
  .bar,.line,.type,.dates{display:flex;align-items:center}
  .bar{gap:9px;font-size:13px;font-weight:550;line-height:1.35}
  .brand{font-weight:750;font-size:11px;letter-spacing:1.5px;text-transform:uppercase;color:#b1f3cf;border-right:1px solid #e0fff35c;padding-right:10px}
  .location{overflow-wrap:anywhere;min-width:0;text-shadow:0 1px 5px #0e342d}
  button{font:inherit;color:#fff;cursor:pointer;border:1px solid #e8fff245;background:#103e39ba;border-radius:13px;flex:none;margin-left:auto;padding:0;width:40px;height:40px;display:grid;place-items:center}
  button:hover{background:#356456}button:focus-visible{outline:3px solid #ffdc93;outline-offset:2px}
  button svg{width:21px;height:21px}
  .eyebrow{font-size:12px;line-height:1.35;color:#c3e8d9;margin-top:12px}
  .headline{font-weight:650;font-size:clamp(21px,6.4cqw,30px);letter-spacing:-.7px;line-height:1.18;margin:5px 0 8px}
  .day{display:block}
  .detail{font-size:14px;line-height:1.4;font-weight:550;color:#ecfff3}
  .detail,.headline,.eyebrow{position:relative;max-width:65%;text-shadow:0 1px 5px #0a2b27}
  .line{justify-content:space-between;gap:12px;min-height:54px;padding:8px 0}
  .line+.line{border-top:1px solid rgba(130,155,146,.22)}
  .type{gap:10px;min-width:0;font-size:14px;font-weight:550;line-height:1.28}
  .bin{width:32px;height:36px;flex:none}
  .dates{align-items:flex-end;flex-direction:column;gap:2px;text-align:right;font-size:14px;white-space:nowrap;font-weight:650;font-variant-numeric:tabular-nums}
  small{display:block;font-weight:400;font-size:12px;color:var(--secondary-text-color,#596c64);line-height:1.35}
  .list{padding:4px 18px 6px}
  .empty{padding:18px}
  @container(max-width:340px){.hero{padding:14px}.scene{right:-20px;height:84%}.list{padding:2px 12px}.type,.dates{font-size:13px}.type{gap:5px}.headline{font-size:21px}}
  @container(min-width:520px){.day{display:inline}.day:after{content:", "}}
  @container(min-width:640px){.hero{padding:16px 24px 23px}.list{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));column-gap:32px}.line:nth-child(2){border:0}.scene{height:115%}}
  @container(min-width:1020px){.list{display:flex;gap:0;padding:16px 0}.line{flex:1;padding:2px 20px}.line+.line{border:0;border-left:1px solid rgba(130,155,146,.28)}}
`;

class RitmicCard extends HTMLElement {
  constructor() {
    super();
    this.attachShadow({mode:"open"});
  }

  static getConfigElement() { return document.createElement(EDITOR); }
  static getStubConfig(hass) {
    const choices = routes(hass);
    return choices.length === 1 ? {entity: choices[0].entity_id} : {};
  }
  getCardSize() { return this._config?.compact ? 4 : 8; }
  setConfig(config) {
    this._config = config;
    this._previous = null;
    this.render();
  }
  set hass(value) {
    this._hass = value;
    this.render();
  }
  render() {
    if (!this._hass || !this._config) return;
    const {entity,compact} = this._config;
    const state = this._hass.states[entity];
    if (this._previous === state && state && this._registry === this._hass.entities) return;
    this._previous = state;
    this._registry = this._hass.entities;
    const data = state?.attributes.ritmic;
    const root = this.shadowRoot;
    if (!data || state.state === "unavailable") {
      const message = entity ? "Program indisponibil. Verifică traseul în editorul cardului."
        : "Alege localitatea în editorul cardului Ritmic Suceava.";
      root.innerHTML = `<style>${STYLE}</style><ha-card class="empty">${message}</ha-card>`;
      return;
    }
    const items = Object.keys(TYPES).filter(key => validDay(data.pickups?.[key]?.date))
      .map(key => ({...data.pickups[key],key})).sort((a,b) => a.date.localeCompare(b.date));
    const next = items.filter(p => p.scope === "door" && p.date === state.state);
    const date = next.length ? new Date(state.state) : null;
    const calendar = calendarFor(this._hass, entity);
    const action = calendar ? "Deschide calendarul de la poartă" : "Vezi detaliile ridicării";
    const headline = date ? '<span class="day">' + upperFirst(dayFormat.format(date)) + '</span>' + dateFormat.format(date) : "Fără dată confirmată";
    const summary = next.map(p => TYPES[p.key][0]).join(" + ") + (next.some(p => p.estimated) ? " · estimare" : "");
    const rows = items.map(p => {
      const day = new Date(p.date);
      const note = p.scope === "point" ? "Punct de colectare" : p.key === "green" ? "La poartă" : "";
      return `<div class="line" role="listitem">
        <div class="type">${bin(p.key)}<div>${TYPES[p.key][0]}${note ? "<small>"+note+"</small>" : ""}</div></div>
        <div class="dates"><time datetime="${p.date}">${shortFormat.format(day)}</time>
          <small>${dayFormat.format(day)}${p.estimated ? " · estimare" : ""}</small>
        </div></div>`;
    }).join("");
    const focus = root.activeElement?.tagName === "BUTTON";
    root.innerHTML = `<style>${STYLE}</style><ha-card>
      <div class="hero">
        ${LANDSCAPE}
        <div class="bar"><span class="brand">Ritmic</span><span class="location"></span>
          <button type="button" aria-label="${action}" title="${action}">${CALENDAR}</button>
        </div>
        <div class="eyebrow">Următoarea ridicare la poartă</div>
        <div class="headline">${headline}</div><div class="detail">${summary}</div>
      </div>
      ${compact || !rows ? "" : '<div class="list" role="list">'+rows+'</div>'}
    </ha-card>`;
    root.querySelector(".location").textContent = data.name;
    const button = root.querySelector("button");
    button.onclick = () => this.dispatchEvent(new CustomEvent("hass-more-info", {
      bubbles:true, composed:true, detail:{entityId: calendar || entity},
    }));
    if (focus) button.focus({preventScroll:true});
  }
}

class RitmicEditor extends HTMLElement {
  constructor() {
    super();
    this.attachShadow({mode:"open"});
    this.shadowRoot.innerHTML = `
      <style>
        label{display:block;margin:12px 0;font:inherit;color:var(--primary-text-color)}
        select{display:block;width:100%;margin:8px 0;padding:12px;font:inherit;color:inherit;
          background:var(--card-background-color);border:1px solid var(--divider-color);border-radius:10px}
        input{accent-color:var(--primary-color);width:18px;height:18px;vertical-align:middle}
        small{color:var(--secondary-text-color);display:block}
      </style>
      <label>Localitate sau traseu<select></select></label>
      <small></small>
      <label><input type="checkbox"> Doar următoarea ridicare la poartă</label>`;
    this.select = this.shadowRoot.querySelector("select");
    this.toggle = this.shadowRoot.querySelector("input");
    this.select.onchange = () => this.change({entity:this.select.value});
    this.toggle.onchange = () => this.change({compact:this.toggle.checked});
  }
  change(fields) {
    this._config = {...this._config,...fields};
    this.dispatchEvent(new CustomEvent("config-changed", {
      detail:{config:this._config}, bubbles:true, composed:true,
    }));
  }
  setConfig(config) {
    this._config = config;
    this.toggle.checked = Boolean(config.compact);
    this.select.value = config.entity ?? "";
  }
  set hass(hass) {
    if (hass.states === this._states) return;
    this._states = hass.states;
    const options = routes(hass).map(s => [s.attributes.ritmic.name,s.entity_id]);
    const key = JSON.stringify(options);
    if (this._key === key) return;
    this._key = key;
    this.select.replaceChildren(new Option("Alege traseul",""), ...options.map(([name,id])=>new Option(name,id)));
    this.select.value = this._config?.entity ?? "";
    this.shadowRoot.querySelector("small").textContent = options.length ? "" :
      "Configurează mai întâi Ritmic Suceava și verifică senzorul pentru următoarea ridicare.";
  }
}

function register() {
  if (!customElements.get(EDITOR)) customElements.define(EDITOR, RitmicEditor);
  if (!customElements.get(TAG)) customElements.define(TAG, RitmicCard);
  window.customCards ??= [];
  if (!window.customCards.some(card => card.type === TAG)) {
    window.customCards.push({
      type: TAG, name: "Ritmic Suceava", preview: true,
      description: "Ridicările la poartă și datele pentru fiecare pubelă.",
      documentationURL: "https://github.com/paulramm88/ritmic-suceava#card-pentru-dashboard",
    });
  }
}

if (customElements.get("home-assistant")) register();
else customElements.whenDefined("home-assistant").then(register);
