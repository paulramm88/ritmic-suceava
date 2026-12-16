# Ritmic Verești

Programul de ridicare a deșeurilor pentru gospodăriile din Verești, Bursuceni, Corocăiești și Hancea. Proiect comunitar independent care folosește programul public din [aplicația Verești](https://veresti.pauldunraid.ro/mobil#deseuri).

## Instalare prin HACS

1. În HACS deschide meniul **⋮ → Custom repositories**. Adaugă `https://github.com/paulramm88/ritmic-veresti` cu tipul **Integration**, apoi apasă **Add**.
2. Caută **Ritmic Verești**, alege **Download** și repornește Home Assistant.
3. În **Settings → Devices & services → Add integration** caută **Ritmic Verești** și alege satul. Poți repeta pasul pentru alt sat.

Integrarea citește o dată pe oră doar fișierul JSON al satului ales. Primești un calendar cu evenimente de o zi întreagă la poartă și cinci senzori de dată. Unul indică următoarea ridicare la poartă, iar ceilalți corespund recipientelor negru, albastru, galben și verde. Atributul `pubele` arată ce se ridică în ziua indicată. Data de azi rămâne vizibilă până la miezul nopții în România. Dacă sincronizarea sursei este mai veche de 48 de ore, entitățile devin indisponibile la verificare.

Pentru o atenționare în seara dinainte, creează o automatizare cu declanșatorul **Calendar**, selectează calendarul „Colectare la poartă” și setează declanșarea cu 5 ore înainte de început. În fusul orar Europe/Bucharest aceasta înseamnă ora 19:00. Alege acțiunea de notificare pentru telefonul tău și folosește mesajul `Mâine se ridică {{ trigger.calendar_event.summary }}.`

## Calendare fără HACS

[Alege satul și copiază adresa calendarului sau a fișierului JSON](https://paulramm88.github.io/ritmic-veresti/).

În Home Assistant, deschide **Settings → Devices & services → Add integration → Remote Calendar**. Copiază adresa calendarului pentru satul tău. Calendarul de la poartă include pubela neagră, albastră și galbenă. Sticla are calendar separat, la punctele de colectare.

| Sat | La poartă | Sticlă la punct | API |
|---|---|---|---|
| Verești | [ICS](https://paulramm88.github.io/ritmic-veresti/v1/veresti.ics) | [ICS](https://paulramm88.github.io/ritmic-veresti/v1/veresti-punct.ics) | [JSON](https://paulramm88.github.io/ritmic-veresti/v1/veresti.json) |
| Bursuceni | [ICS](https://paulramm88.github.io/ritmic-veresti/v1/bursuceni.ics) | [ICS](https://paulramm88.github.io/ritmic-veresti/v1/bursuceni-punct.ics) | [JSON](https://paulramm88.github.io/ritmic-veresti/v1/bursuceni.json) |
| Corocăiești | [ICS](https://paulramm88.github.io/ritmic-veresti/v1/corocaiesti.ics) | [ICS](https://paulramm88.github.io/ritmic-veresti/v1/corocaiesti-punct.ics) | [JSON](https://paulramm88.github.io/ritmic-veresti/v1/corocaiesti.json) |
| Hancea | [ICS](https://paulramm88.github.io/ritmic-veresti/v1/hancea.ics) | [ICS](https://paulramm88.github.io/ritmic-veresti/v1/hancea-punct.ics) | [JSON](https://paulramm88.github.io/ritmic-veresti/v1/hancea.json) |

[Remote Calendar](https://www.home-assistant.io/integrations/remote_calendar/) verifică în mod implicit calendarul o dată la 24 de ore. Dacă ai instalat deja integrarea prin HACS, adaugă separat doar calendarele suplimentare de care ai nevoie.

## Date și limite

Programul acoperă 120 de zile, în fusul Europe/Bucharest. Sunt incluse ridicările mutate sau suplimentare, iar cele anulate dispar. Săptămânile pare și impare urmează calendarul ISO. Programul satului Hancea pentru pubela neagră este confirmat local în aplicație. Nu se includ regulile specifice unei străzi, firmele și campaniile fără repartizare pe sate.

GitHub Actions verifică sursa la fiecare șase ore. Dacă generarea eșuează, rămâne disponibilă ultima versiune publicată. Verifică data ultimei actualizări și anunțurile operatorului pentru schimbări de ultim moment. [GitHub poate opri rulările programate după 60 de zile de inactivitate](https://docs.github.com/en/actions/reference/workflows-and-actions/events-that-trigger-workflows#schedule). În acest caz, administratorul reactivează fluxul **Publicare program** din Actions.

## API v1

Cereri GET fără autentificare la `https://paulramm88.github.io/ritmic-veresti/v1/{sat}.json`. Folosește `veresti`, `bursuceni`, `corocaiesti` sau `hancea`. Calendarele sunt disponibile la `{sat}.ics` și `{sat}-punct.ics` în același director.

- `generated_at` este momentul sincronizării în UTC. `through` este ultima zi acoperită, inclusiv.
- `pickups` conține datele ordonate. Filtrează după ziua locală curentă și după `scope` (`door` sau `point`).
- `bins` conține codurile recipientelor din `labels`. Două pubele pot fi ridicate împreună.
- `change` poate fi `move`, `extra` sau `null`. Data este cea efectivă.

## Dezvoltare

Cu Python 3.14 într-un mediu virtual, rulează `python -m pip install -r requirements.txt`, apoi `python -m unittest test_generate` și `python generate.py`. Directorul `public/` conține fișierele pentru GitHub Pages. Generatorul citește anonim datele publice în memorie și exportă numai programul, fără textul liber al înregistrărilor.

Codul este distribuit sub [licența MIT](LICENSE). Programul de colectare provine din aplicația Verești.
