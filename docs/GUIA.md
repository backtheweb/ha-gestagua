# Comptador d'aigua intel·ligent a Home Assistant (Gestagua · Bluesphere)

Guia pas a pas per veure a Home Assistant el consum d'aigua **hora a hora** del comptador intel·ligent que ha instal·lat l'Ajuntament (Gestagua). També inclou un **avís de possibles fuites**.

> Provada a Vidreres (Aiguaviva Parc) amb comptadors **Adimetering UWM15**. Hauria de funcionar a qualsevol lloc on Gestagua ofereixi l'oficina virtual **Bluesphere** amb telelectura.

---

## Què necessites

- **Home Assistant** 2025.11 o més nou.
- **HACS** instal·lat (recomanat). Si no el tens: <https://hacs.xyz/docs/use/>.
- Un **compte a l'oficina virtual Bluesphere**: <https://bluesphereov.gestagua.es>.
- Que el teu comptador sigui **intel·ligent**: a Bluesphere ha d'aparèixer l'apartat **"Contador Inteligente"**.

---

## Pas 1 · Crea el compte a Bluesphere (si encara no en tens)

1. Entra a <https://bluesphereov.gestagua.es> i clica **"Crear cuenta"**.
2. Necessitaràs el teu **DNI** i el **número de contracte**, que surt a la factura de l'aigua com a *Referència de Cont.*
3. Activa el compte amb l'enllaç que t'arribarà per correu.
4. Entra-hi i comprova que, a **Contador Inteligente**, veus el gràfic de consum per hores.

> ⚠️ **No activis la verificació en dos passos (2FA)** a Bluesphere: la integració no la suporta.

---

## Pas 2 · Instal·la la integració

### Opció A · Amb HACS (recomanada)

1. A Home Assistant, obre **HACS**.
2. Clica els tres punts **⋮** (a dalt a la dreta) → **Repositoris personalitzats**.
3. Enganxa l'URL del repositori: `https://github.com/backtheweb/ha-gestagua`
4. A **Tipus**, tria **Integració** i clica **Afegeix**.
5. Busca **Gestagua Bluesphere** a HACS i clica **Descarrega**.
6. **Reinicia Home Assistant**: *Configuració → ⋮ → Reinicia Home Assistant*. Ha de ser un reinici complet; el reinici ràpid no serveix.

### Opció B · Manual

1. Descarrega el repositori (botó **Code → Download ZIP** a GitHub).
2. Copia la carpeta `custom_components/gestagua` dins la carpeta `config/custom_components/` del teu Home Assistant. Ho pots fer amb l'add-on *Samba share* o *File editor*.
3. **Reinicia Home Assistant** (reinici complet).

---

## Pas 3 · Configura-la

1. Ves a **Configuració → Dispositius i serveis → Afegeix integració**.
2. Busca **Gestagua Bluesphere**.
3. Omple el formulari:
   - **Usuari o DNI**: el mateix que fas servir a Bluesphere.
   - **Contrasenya**: la de Bluesphere.
   - **Dies d'històric a importar**: el valor per defecte (365) ja va bé. Les dades del portal comencen quan es va activar la telelectura del teu comptador.
4. Si tens més d'un contracte amb comptador intel·ligent, et demanarà quin vols.

En uns segons apareixerà el dispositiu **Water meter &lt;número de comptador&gt;** amb aquests sensors:

| Sensor | Què indica |
|---|---|
| Consum d'ahir | Litres gastats ahir |
| Consum nocturn d'ahir (00-06h) | Litres gastats de matinada. Hauria de ser gairebé 0 |
| Consum horari mínim d'ahir | L'hora d'ahir amb menys consum. **Si no és 0, l'aigua no s'ha aturat mai** |
| Consum dels últims 7 dies | Litres de la darrera setmana |
| Darrera telelectura | Quan es van rebre les últimes dades |
| Alarmes actives | Alarmes que té ara el comptador (fuita, canonada buida, gel…) |
| Darrera alarma del comptador | L'última alarma i l'historial dels últims 90 dies |
| **Possible fuita** | S'encén si el comptador té una alarma de fuita activa, o si ahir no hi va haver cap hora per sota del llindar |

> ℹ️ **Les dades arriben amb un dia de retard.** És com funciona la plataforma: avui veuràs el consum d'ahir. Per veure tendències i fuites ja va bé.

---

## Pas 4 · Afegeix-la al tauler d'Energia (opcional)

1. **Configuració → Taulers → Energia**.
2. Pestanya **Aigua** → **Afegeix una font d'aigua**.
3. A *Consum d'aigua*, tria **Gestagua &lt;número de contracte&gt;**.
4. Desa.

Al tauler d'Energia, pestanya **Aigua**, veuràs el consum per hores, dies, mesos i anys. Recorda que les dades d'avui encara no hi seran.

---

## Pas 5 · Rep un avís al mòbil si hi ha una fuita

1. **Configuració → Automatitzacions i escenes → Crea automatització → Crea una automatització nova**.
2. Clica **⋮ → Edita en YAML** i enganxa-hi això. Canvia `XXXX` pel número del teu comptador i `el_teu_mobil` pel nom del teu mòbil a l'app de Home Assistant:

```yaml
alias: "Aigua: possible fuita"
triggers:
  - trigger: state
    entity_id: binary_sensor.water_meter_XXXX_possible_fuita
    to: "on"
actions:
  - action: notify.mobile_app_el_teu_mobil
    data:
      title: "💧 Possible fuita d'aigua"
      message: >
        El comptador indica que l'aigua no s'atura mai
        (mínim d'ahir: {{ state_attr('binary_sensor.water_meter_XXXX_possible_fuita', 'yesterday_min_hourly_l') }} L/h).
        Revisa cisternes, aixetes, el termo i la clau de pas.
mode: single
```

3. Desa.

> El nom exacte de l'entitat el trobaràs a *Configuració → Dispositius i serveis → Gestagua Bluesphere → el dispositiu*. Pot canviar segons l'idioma de Home Assistant.

### Canviar la sensibilitat de l'avís

*Configuració → Dispositius i serveis → Gestagua Bluesphere → Configura* → **Llindar de possible fuita** (per defecte, 2 L/h). Si cada hora d'ahir va gastar com a mínim aquesta quantitat, el sensor s'encén.

---

## Si tens una fuita: com trobar-la

1. **Cisternes**: posa unes gotes de colorant al dipòsit i espera 20 minuts sense tirar la cadena. Si l'aigua de la tassa es tenyeix, la cisterna perd.
2. **Termo**: mira si la vàlvula de seguretat degota.
3. **Claus de pas petites**: tanca-les una per una (cisternes, aigüeres, termo, reg) i mira si s'atura el cabal a la pantalla del comptador.
4. **Tub fins al comptador**: tanca la clau de pas general de casa. Si el comptador continua marcant cabal, la fuita és entre el comptador i casa. Per a aquesta prova, la clau de pas ha de tancar del tot.

---

## Problemes habituals

| Problema | Solució |
|---|---|
| "Usuari o contrasenya incorrectes" | Comprova que pots entrar a <https://bluesphereov.gestagua.es> amb les mateixes dades |
| "Verificació en dos passos activada" | Desactiva el 2FA a Bluesphere (perfil d'usuari) |
| "Cap contracte té comptador intel·ligent" | El teu comptador encara no té telelectura. Pregunta-ho a l'Ajuntament |
| La integració no apareix a la llista | Has fet un **reinici complet** de Home Assistant? |
| Els sensors surten buits | És normal durant les primeres hores; les dades d'ahir arriben al llarg del dia |

---

## Privadesa

- L'usuari i la contrasenya es guarden **només al teu Home Assistant**.
- La integració parla directament amb Gestagua (`smartcloud.gestagua.es`), igual que la web oficial.
- No desa ni mostra dades personals del contracte (IBAN, noms…).

## Avís

És un projecte de la comunitat, sense cap relació amb Gestagua ni amb l'Ajuntament. Si Gestagua canvia la seva web, pot deixar de funcionar. Si passa, obre una incidència al repositori.
