# Gestagua Bluesphere per a Home Assistant

[![Obre el repositori al Mercat de Home Assistant](https://my.home-assistant.io/badges/marketplace_repository.svg)](https://my.home-assistant.io/redirect/marketplace_repository/?owner=backtheweb&repository=ha-gestagua&category=integration)

Integració **no oficial** que porta a Home Assistant el consum d'aigua **hora a hora** dels comptadors intel·ligents gestionats per **Gestagua**. Són les mateixes dades que veus a l'oficina virtual [Bluesphere](https://bluesphereov.gestagua.es), a l'apartat *Contador Inteligente*. També inclou un **avís de possibles fuites**, a partir de les alarmes del mateix comptador i del consum nocturn.

> Provada a Vidreres (Aiguaviva Parc) amb comptadors **Adimetering UWM15**. Hauria de funcionar a qualsevol lloc on Gestagua ofereixi Bluesphere amb telelectura.

## Què fa

- Llegeix **automàticament** el consum del comptador cada 3 hores, sense que hagis de fer res.
- Importa el consum **hora a hora** com a estadística de llarga durada (`gestagua:water_<contracte>`, en m³), que pots fer servir al **tauler d'Energia → Aigua**.
- Recupera l'**històric** la primera vegada (per defecte, 365 dies).
- Crea sensors de consum d'ahir, consum nocturn, consum horari mínim, últims 7 dies, darrera lectura i alarmes del comptador.
- Té un sensor de **possible fuita** que s'encén si el comptador té una alarma de fuita activa o si ahir l'aigua no es va aturar en cap hora.

⚠️ **Les dades arriben amb un dia de retard.** És com funciona la plataforma: avui veuràs el consum d'ahir.

ℹ️ **Aquesta versió no llegeix les factures ni calcula el cost en euros.** Només fa servir la telelectura del comptador. El cost està previst per a una segona fase (vegeu el [full de ruta](#full-de-ruta)).

---

## Què necessites

- **Home Assistant 2026.11** o més nou, que ja porta el **Mercat** (*Marketplace*) integrat. No cal instal·lar res més.
- Per connectar repositoris personalitzats, el Mercat et demanarà que hi **vinculis un compte de GitHub** (només el primer cop).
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

### Opció A · Amb el Mercat (recomanada)

La via més ràpida és clicar el botó **Obre el repositori al Mercat** de dalt de tot d'aquesta pàgina. Si no, fes-ho a mà:

1. A Home Assistant, ves a **Configuració → Mercat** (*Marketplace*).
2. A dalt a la dreta, clica **Afegeix des d'un enllaç** (*Add from link*).
3. A **Enllaç de GitHub**, enganxa `https://github.com/backtheweb/ha-gestagua` (o `backtheweb/ha-gestagua`). Si et demana el **Tipus**, tria **Integració**.
4. Clica **Afegeix**.
5. Obre **Gestagua Bluesphere** i clica **Descarrega**.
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

---

## Castellano (resumen)

Integración no oficial para traer a Home Assistant el consumo de agua **hora a hora** de los contadores inteligentes gestionados por **Gestagua** (oficina virtual Bluesphere), con aviso de **posible fuga**.

1. Crea una cuenta en <https://bluesphereov.gestagua.es> (DNI y número de contrato de la factura). No actives la verificación en dos pasos.
2. Instala la integración (Home Assistant 2026.11 o posterior): *Ajustes → Mercado* → *Añadir desde enlace* (*Add from link*) → `https://github.com/backtheweb/ha-gestagua` (tipo *Integración*) → descarga **Gestagua Bluesphere** → reinicio completo de Home Assistant.
3. *Ajustes → Dispositivos y servicios → Añadir integración → Gestagua Bluesphere* → usuario (DNI) y contraseña de Bluesphere.
4. Opcional: tablero de Energía → Agua → *Gestagua &lt;contrato&gt;*.

Los datos llegan con **un día de retraso**. Esta versión **no lee las facturas ni calcula el coste**; está previsto para una segunda fase.

---

## Full de ruta

**Fase 1 (aquesta versió, v0.1):** consum per hores automàtic, sensors del dia anterior, alarmes del comptador i avís de possible fuita.

**Fase 2 (prevista):** cost en euros a partir de les factures, per al tauler d'Energia, i comparació entre els m³ facturats i els de la telelectura. S'estudiaran dues vies:
- Llegir les factures automàticament des de Bluesphere, un cop cada trimestre, quan n'arribi una de nova.
- Importar la factura en PDF manualment amb un script.

**Més endavant:** lectura directa del comptador en temps real (wM-Bus), si s'aconsegueix la clau del comptador.

## Per a desenvolupadors

La integració fa servir la mateixa API que la web oficial: `https://smartcloud.gestagua.es/SmartCloudRest.svc/rest/postCall/PUBLIC/<mètode>/` (POST amb JSON). Mètodes que fa servir:

| Mètode | Ús |
|---|---|
| `ov_loginOTP` | Inici de sessió → token |
| `ov_getContratosDelTitular` | Contractes del titular |
| `ov_esContadorConTelelectura` | Comprova si el comptador té telelectura |
| `ov_obtenerTiposDeSuministroDeContrato` | Tipus de subministrament i número de comptador |
| `ov_obtenerTelelecturasPorFiltro` | Consum (`RatioDeMuestreo`: 0 hora, 1 dia, 2 mes) |
| `ov_getAlarmasFabricante` | Alarmes del comptador (2208 = fuita) |
| `ov_getAlarmasTelelectura` | Alarmes de telelectura |

Les aportacions són benvingudes: obre una *issue* o una *pull request*.

## Llicència

MIT
