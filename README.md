# Ritmic Verești

Programul de ridicare a deșeurilor pentru gospodăriile din Verești, Bursuceni, Corocăiești și Hancea. Proiect comunitar independent care folosește programul public din [aplicația Verești](https://veresti.pauldunraid.ro/mobil#deseuri).

[Calendare și API JSON](https://paulramm88.github.io/ritmic-veresti/)

În Home Assistant, deschide **Settings → Devices & services → Add integration → Remote Calendar**. Copiază adresa calendarului pentru satul tău. Calendarul de la poartă include pubela neagră, albastră și galbenă. Sticla are calendar separat, la punctele de colectare.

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
