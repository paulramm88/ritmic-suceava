import { chromium } from "playwright";
import { readFile } from "node:fs/promises";
import assert from "node:assert/strict";
import { resolve } from "node:path";

const browser = await chromium.launch(process.env.PW_BROWSER ? { executablePath: process.env.PW_BROWSER } : {});
const page = await browser.newPage({ viewport: {width: 390, height: 620}, deviceScaleFactor: 1.5 });
const errors = [];
page.on("pageerror", e => errors.push(e.message));
try {
  await page.setContent(`<!doctype html><meta charset="utf-8"><style>
    body{margin:12px;background:#0b211a;color:#edf8f1;font-family:system-ui;--card-background-color:#142d26;--primary-text-color:#edf8f1;--secondary-text-color:#b1c9be}
    ritmic-suceava-card{display:block}
  </style><home-assistant></home-assistant>`);
  const source = await readFile(resolve('custom_components/ritmic_veresti/ritmic-suceava-card.js'),'utf8');
  await page.addScriptTag({type:"module",content:source});
  await page.evaluate(()=>customElements.define("home-assistant",class extends HTMLElement{}));
  await page.waitForFunction(()=>customElements.get("ritmic-suceava-card") !== undefined);
  await page.evaluate(()=>{
    const C = customElements.get("ritmic-suceava-card");
    const route = (id,name,values,next) => ({
      entity_id:id,state:next,attributes:{ritmic:{name,route:id,pickups:values}}
    });
    const pickup = (date,scope="door")=>({date,scope});
    const sensor="sensor.renamed";
    const cal="calendar.any_name";
    const h = window.ha = {
      states:{
        [sensor]: route(sensor,"Corocăiești",{
          black:pickup("2026-12-21"),blue:pickup("2026-12-29"),yellow:pickup("2026-12-29"),green:pickup("2026-12-24","point")
        },"2026-12-21"), [cal]:{entity_id:cal,state:"off",attributes:{}}
      },
      entities:{ [sensor]:{device_id:"A"}, [cal]:{device_id:"A"} }
    };
    const c=window.testCard=new C();
    c.setConfig(C.getStubConfig(h));c.hass=h;document.body.append(c);
    document.addEventListener("hass-more-info",e=>window.opened=e.detail.entityId);
    window.second=route("sensor.second","Suceava · Strada Depoului",{wet:pickup("2027-01-03")},"2027-01-03");
  });
  const card=page.locator('ritmic-suceava-card');
  assert.equal(await card.locator('.line').count(),4);
  assert.match(await card.locator('ha-card').innerText(),/Luni\s*21 decembrie/);
  assert.match(await card.locator('ha-card').innerText(),/Punct de colectare/);
  await card.getByRole('button').click();
  assert.equal(await page.evaluate(()=>window.opened),'calendar.any_name');
  await page.mouse.move(0,0);
  for(const width of [320,390,760,1280]){
    await page.setViewportSize({width,height:620});
    assert.ok(await card.locator('ha-card,.line,.type,.dates').evaluateAll(els=>els.every(el=>el.scrollWidth<=el.clientWidth+1)), 'overflow '+width);
    if(process.env.PREVIEW) await card.screenshot({path:resolve(process.env.PREVIEW,'card-'+width+'.png')});
  }
  await page.evaluate(()=>{
    const h=window.ha;h.states[window.second.entity_id]=window.second;
    const c=window.testCard;const ed=c.constructor.getConfigElement();
    ed.hass=h;ed.setConfig({entity:"sensor.renamed"});
    ed.addEventListener("config-changed",e=>c.setConfig(e.detail.config));
    document.body.append(ed);
  });
  await page.locator("select").selectOption("sensor.second");
  assert.equal(await card.locator('.line').count(),1);
  assert.match(await card.locator('ha-card').innerText(),/Fracția umedă/);
  await page.locator("input").check();
  assert.equal(await card.locator('.line').count(),0);
  await page.locator("input").uncheck();
  await page.evaluate(()=>{
    const h=window.ha;
    const s=structuredClone(h.states["sensor.renamed"]);
    s.state="2026-12-29";delete s.attributes.ritmic.pickups.black;
    s.attributes.ritmic.name='<b>Text simplu</b>';
    h.states={...h.states,[s.entity_id]:s}; window.testCard.hass=h;
  });
  await page.locator("select").selectOption("sensor.renamed");
  assert.match(await card.locator('ha-card').innerText(),/Hârtie și carton \+ Plastic și metal/);
  assert.equal(await card.locator('.location b').count(),0);
  assert.doesNotMatch(await card.locator('.detail').innerText(),/Sticlă/);
  await page.evaluate(()=>{window.testCard.hass={...window.ha,states:{}}});
  assert.match(await card.locator('ha-card').innerText(),/indisponibil/);
  assert.deepEqual(errors,[]);
  console.log("OK: picker, calendar, layout, multiple routes, compact mode, shared dates, point collection, unavailable state");
} finally { await browser.close(); }
