# Ritmic Suceava

Calendare de colectare pentru gospodării, API JSON și integrare comunitară pentru Home Assistant. [Caută programul după comună, oraș, sat sau stradă](https://paulramm88.github.io/ritmic-suceava/).

**Acoperire** · 29 de comune și orașe din lotul 2 Moara, plus străzile din graficul separat al municipiului Suceava. Restul județului are și alți operatori. Sunt disponibile 143 de selecții, fiecare cu calendar și fișier JSON.

## Instalare prin Marketplace

În Home Assistant 2026.11 sau mai nou, folosește un cont de administrator.

1. [Deschide Ritmic Suceava în Marketplace](https://my.home-assistant.io/redirect/marketplace_repository/?owner=paulramm88&repository=ritmic-suceava&category=integration). Dacă ți se cere, conectează contul GitHub și confirmă adăugarea depozitului.
2. Apasă **Instalează**, verifică versiunea și confirmă cu **Instalează**. Repornește Home Assistant doar dacă ți se solicită.
3. Alege comuna sau orașul, apoi satul sau strada dacă sunt mai multe trasee. De exemplu, pentru Corocăiești alege **Verești → Corocăiești**.

Dacă linkul nu se deschide, mergi la **Configurare → Marketplace** și caută **Ritmic Suceava**. Dacă nu apare, apasă **Adaugă prin link**, introdu `https://github.com/paulramm88/ritmic-suceava` și apasă **Adaugă**. Alege **Integrare** dacă ți se cere, apoi deschide **Ritmic Suceava** și continuă de la pasul 2.

Dacă formularul nu apare după instalare sau vrei să adaugi altă zonă, mergi la **Configurare → Dispozitive și servicii → Adaugă integrare** și caută **Ritmic Suceava**.

**Trecerea de la `ritmic-veresti` la `ritmic-suceava`** · Pentru Ritmic actualizează integrarea la 2.0.1 sau mai recentă și repornește Home Assistant pentru a aplica actualizarea. Dacă actualizarea nu apare, verifică adresa depozitului de mai sus. Păstrează intrarea existentă din Home Assistant. Domeniul intern `ritmic_veresti` și identificatorii entităților sunt aceiași.

**Pentru abonamentele ICS și clienții API Ritmic** · Înlocuiește `/ritmic-veresti/v1/` cu `/ritmic-suceava/v1/` în adresele salvate. Numele fișierelor rămân aceleași. De exemplu, pentru Verești folosește [calendarul la poartă](https://paulramm88.github.io/ritmic-suceava/v1/veresti.ics) sau [programul JSON](https://paulramm88.github.io/ritmic-suceava/v1/veresti.json).

**Pentru ceilalți operatori și programul manual din 1.2.x** · Instalează separat [Salubritate Suceava](https://github.com/paulramm88/salubritate-suceava). Aceste intrări nu mai funcționează în Ritmic Suceava 2.0.0. Notează datele manuale înainte de actualizare, configurează zona în noua integrare și verifică automatizările înainte să dezactivezi intrarea veche. Entitățile nu se transferă automat. Pentru JSON și ICS, înlocuiește `/ritmic-veresti/v1/` cu `/salubritate-suceava/v1/` în adresele celorlalți operatori, păstrând numele fișierului.

Primești calendarul ridicărilor de la poartă, un senzor pentru următoarea ridicare și senzori de dată pentru fracțiile cunoscute în zona aleasă. Atributul `pubele` indică recipientele din ziua respectivă. Punctele pentru sticlă sunt separate de calendarul de la poartă. Ziua de azi rămâne vizibilă până la miezul nopții în România.

Pentru un memento la ora 19 în seara dinainte, creează o automatizare cu declanșatorul **Calendar**, selectează calendarul „Colectare la poartă” și setează declanșarea cu 5 ore înainte de început. Folosește fusul Europe/Bucharest, alege acțiunea de notificare pentru telefonul tău și introdu mesajul `Mâine se ridică {{ trigger.calendar_event.summary }}.`

## Card pentru dashboard

Începând cu versiunea **2.1.0**, integrarea include cardul **Ritmic Suceava**. Nu trebuie să instalezi alte carduri sau să editezi fișiere YAML.

<img src="docs/ritmic-card.png" width="366" alt="Exemplu pentru Corocăiești cu următoarea ridicare la poartă și datele pentru fiecare pubelă">

1. Configurează cel puțin un traseu. Dacă ai actualizat integrarea, repornește Home Assistant. Reîncarcă pagina în browser sau redeschide aplicația.
2. Deschide dashboardul dorit și alege **Modifică panou → Adaugă card**. Caută **Ritmic Suceava**.
3. Alege localitatea sau traseul și salvează. Pentru un afișaj compact, bifează **Doar următoarea ridicare la poartă**.

Cardul folosește senzorul **Următoarea ridicare la poartă**. Păstrează-l activ. Datele din listă sunt ordonate cronologic, iar sticla colectată la punct este marcată separat. Butonul din dreapta sus deschide calendarul traseului sau detaliile senzorului dacă acel calendar nu este disponibil.

Pentru două trasee, adaugă câte un card pentru fiecare. Integrarea lasă neschimbate cardurile existente.

<details>
<summary>Exemplu YAML pentru Corocăiești</summary>

```yaml
type: custom:ritmic-suceava-card
entity: sensor.ritmic_corocaiesti_urmatoarea_ridicare_la_poarta
compact: false
```

Înlocuiește identificatorul cu cel al senzorului pentru traseul tău.
</details>

## Surse și limite

| Zonă | Program disponibil |
|---|---|
| [Lotul 2 Moara · grafic Ritmic](https://esitreabata.ro/estt2/wp-content/uploads/2025/05/GraficColectare_DeseuriMunicipale.pdf) | Reziduale, hârtie/carton și plastic/metal. Calendarul comun al unei comune se aplică și satelor sale. Salcea, Ipotești, Șcheia și Verești au selecții separate. |
| [Comuna Verești · graficul primăriei](https://comunaveresti.ro/wp-content/uploads/2026/03/27_Grafic_UATVeresti_Colectare_Deseuri.pdf) | Reziduale luni în Bursuceni și Corocăiești, miercuri în Verești și Hancea (confirmare locală pentru Hancea). În toate cele patru sate, reciclabile marți în săptămânile impare și sticlă la punct joi în săptămânile pare. |
| [Municipiul Suceava · tabel Ritmic](https://ritmic-com.ro/program-colectare-deseuri-urban-municipiul-suceava/) | 101 străzi și repere distincte pentru case. Ambele coloane indică fracția umedă. [Graficul PDF](https://ritmic-com.ro/wp-content/uploads/2021/12/Program-colectare-deseuri-urban-Municipiul-Suceava.xlsx-Sheet3.pdf) datează din 2021. Confirmă ziua cu operatorul înainte de a te baza pe ea. |
| Sticlă la punct | Calendare și senzori doar pentru comuna Verești, [Salcea](https://primariasalcea.ro/media/2025%20-%20Anunturi/03_Grafic%20UAT%20Salcea%20-%20ridicare%20de%C8%99euri.pdf) și [Liteni](https://primaria-liteni.ro/wp-content/uploads/2025/05/Grafic-colectare-deseuri.pdf). |

Sunt excluse platformele de blocuri, firmele și campaniile speciale. Graficele regulate folosesc săptămâna ISO. Verifică separat anunțurile operatorului pentru sărbători și mutări temporare.

## Abonare la calendare ICS

Din [pagina programelor](https://paulramm88.github.io/ritmic-suceava/) copiază adresa calendarului dorit. În Home Assistant mergi la **Configurare → Dispozitive și servicii → Adaugă integrare → Remote Calendar**. [Remote Calendar](https://www.home-assistant.io/integrations/remote_calendar/) verifică implicit calendarul o dată la 24 de ore.

## API v1

[Directorul Ritmic](https://paulramm88.github.io/ritmic-suceava/v1/coverage.json) listează cele 30 de unități administrative și traseele lor. Câmpul `lot` este 2 pentru zona Moara și nul pentru municipiul Suceava.

[Catalogul JSON](https://paulramm88.github.io/ritmic-suceava/v1/index.json) conține identificatorul `id`, numele, unitatea administrativă `uat`, recipientele și sursele fiecărei selecții. Toate adresele acceptă GET fără autentificare.

| Resursă | Exemplu |
|---|---|
| Program pe 120 de zile | [v1/mihoveni.json](https://paulramm88.github.io/ritmic-suceava/v1/mihoveni.json) |
| Evenimente de o zi întreagă la poartă | [v1/prelipca.ics](https://paulramm88.github.io/ritmic-suceava/v1/prelipca.ics) |
| Calendar la punct dacă există `point_source` | [v1/liteni-punct.ics](https://paulramm88.github.io/ritmic-suceava/v1/liteni-punct.ics) |
| Stradă din municipiul Suceava | [v1/suceava-depoului.json](https://paulramm88.github.io/ritmic-suceava/v1/suceava-depoului.json) |
| Programul inițial Verești | [v1/veresti.json](https://paulramm88.github.io/ritmic-suceava/v1/veresti.json) |

- `generated_at` este momentul generării în UTC. `through` este ultima zi acoperită, inclusiv.
- `pickups` conține datele ordonate. Filtrează după ziua locală curentă și după `scope` (`door` sau `point`).
- `bins` conține codurile din `labels`. Două pubele pot fi ridicate împreună. `wet` reprezintă fracția umedă din municipiu.
- `change` poate fi `move`, `extra` sau `null`. Data este cea efectivă.

## Actualizare și verificare

GitHub Actions regenerează la șase ore toate cele 143 de programe din [regulile locale](county.py) și [lista străzilor](streets.json). Generarea calendarelor și a fișierelor JSON funcționează offline. Modificările din aplicația Verești nu se propagă automat.

Pentru traseele Ritmic, editează programul doar aici. La publicare, [fișierul de sincronizare](https://paulramm88.github.io/ritmic-suceava/v1/ritmic-rules.json) include zilele de colectare, săptămânile pare sau impare, sticla, străzile din Suceava și excepțiile. [Salubritate Suceava](https://github.com/paulramm88/salubritate-suceava) preia datele la următoarea rulare a fluxului „Publicare program”, programat la șase ore. Pentru preluare mai rapidă, după publicarea Ritmic pornește manual acel flux în proiectul județean.

Aplicația Verești verifică orar [programul comunei](https://paulramm88.github.io/ritmic-suceava/v1/veresti-colectare.json). Pentru gospodării folosește regulile din `LOT`, `GLASS` și `CHANGES` din [county.py](county.py). Pentru firme și instituții, editează zilele și eventualele excepții în `VERESTI_SERVICES` din același fișier. Cheia `campaign` conține anunțul campaniilor speciale. Aceste patru înregistrări suplimentare apar doar în aplicația comunei. Sursa nu primește date de la utilizatorii aplicației.

Pentru o excepție confirmată, editează `CHANGES` în `county.py`. Cheia conține identificatorul traseului și grupul de recipiente, de exemplu `("corocaiesti", ("black",))`, `("hancea", ("blue", "yellow"))` sau `("veresti", ("green",))`. Valoarea este o listă de dicționare cu `kind` (`move`, `cancel` sau `extra`) și `date` în format `AAAA-LL-ZZ`. Pentru `move`, adaugă `to` cu noua dată. Specifică fiecare traseu afectat. Publicarea pornește și la modificarea regulilor pe ramura principală.

Separat, fluxul **Verificare grafice Ritmic** compară zilnic PDF-ul lotului 2 și tabelul municipal cu regulile salvate. Diferențele sau indisponibilitatea surselor semnalează o eroare în Actions și necesită verificare manuală. Generarea unui fișier nou nu confirmă că operatorul a actualizat graficul.

Home Assistant verifică fișierul zonei o dată pe oră. Dacă fișierul este mai vechi de 48 de ore, entitățile devin indisponibile la verificare. [GitHub poate opri rulările programate după 60 de zile de inactivitate](https://docs.github.com/en/actions/reference/workflows-and-actions/events-that-trigger-workflows#schedule). În acest caz, administratorul reactivează fluxurile din Actions.

Pentru dezvoltare, cu Python 3.14 într-un mediu virtual, rulează `python -m pip install -r requirements.txt pypdf==7.4.0`, `python -m unittest test_generate`, `python audit_sources.py` și `python generate.py`. Directorul `public/` conține fișierele pentru GitHub Pages.

Codul este distribuit sub [licența MIT](LICENSE). Proiect independent de operator și de primării.
