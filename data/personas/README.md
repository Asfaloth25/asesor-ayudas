# Personas sintéticas (W5)

Generadas con `uv run python -m eval.gen_personas --n 30 --seed 7`. **Solo datos sintéticos.**
Las etiquetas `gold` y `gold_marks` las calcula el oráculo (`eval/oracle.py`) a partir de los
`oracle` de las fichas, así que si cambia una ficha hay que regenerar las personas.

## Vocabulario del perfil oculto (`hidden_profile`)

Los `field` y `oracle` de las fichas solo pueden usar estos campos.

| Campo | Tipo | Significado |
|---|---|---|
| `municipality` | str | Municipio de empadronamiento |
| `age` | int | Edad |
| `residence.legal_years` | float | Años de residencia legal en España |
| `residence.madrid_years` | float | Años viviendo (empadronado/a) en la Comunidad de Madrid |
| `employment.status` | str | employed · unemployed · retired · inactive · self_employed |
| `employment.registered_job_seeker` | bool | Inscrito/a como demandante de empleo |
| `employment.involuntary_unemployment` | bool | Perdió el empleo sin dejarlo voluntariamente |
| `employment.exhausted_benefit` | bool | Ha agotado la prestación contributiva |
| `employment.contributed_days_6y` | int | Días cotizados en los últimos 6 años |
| `employment.company_director` | bool | Administrador/a de una sociedad mercantil en activo |
| `income.own_monthly_eur` | float | Ingresos propios al mes |
| `income.household_monthly_eur` | float | Ingresos de todo el hogar al mes |
| `income.has_regular_income` | bool | Tiene una fuente regular de ingresos |
| `household.adults` / `household.minors` | int | Adultos y menores en el hogar (incluida la persona) |
| `household.single_parent` | bool | Familia monoparental |
| `household.large_family` | bool | Título de familia numerosa |
| `household.child_disability` | bool | Hijo/a o menor a cargo con discapacidad ≥33 % |
| `household.school_children` | int | Hijos/as en Infantil, Primaria o ESO en centro público o concertado |
| `household.school_meal_place` | bool | Algún hijo/a tiene plaza de comedor escolar |
| `household.children_under3` | int | Hijos/as menores de 3 años |
| `household.under3_private_nursery` | bool | El menor de 3 años va (o tiene plaza) a una escuela infantil privada no sostenida con fondos públicos |
| `household.pregnancy_or_baby` | bool | Embarazo de 21 semanas o más, o hijo/a nacido o adoptado hace menos de 2 años |
| `wealth.net_eur` | float | Patrimonio neto sin la vivienda habitual |
| `health.disability_pct` | int | Grado de discapacidad reconocido |
| `benefits.imv` | bool | Cobra el Ingreso Mínimo Vital |
| `benefits.bono_social_electrico` | bool | Tenía el bono social eléctrico a 31/12 del año anterior |
| `benefits.other_child_benefit` | bool | Cobra otra prestación por hijo de la misma naturaleza |
| `electricity.supply_holder` | bool | El contrato de la luz está a su nombre |
| `electricity.pvpc` | bool | Tiene la tarifa PVPC |
| `housing.tenure` | str | rent · own · family · other |
| `housing.rent_contract` | bool | Tiene (o va a firmar) contrato de alquiler a su nombre |
| `housing.rent_eur` | float | Alquiler mensual |
| `housing.room` | bool | Alquila una habitación, no una vivienda entera |
| `housing.owns_home` | bool | Alguien del hogar es dueño de una vivienda en España |

## Umbrales que usan los oráculos (valores de 2026)

- SMI 2026: 1.221 €/mes (14 pagas, RD 126/2026); 75 % = 915,75 €.
- IPREM 14 pagas: 8.400 €/año (presupuestos prorrogados).
- IMV, renta garantizada individual 2026: 733,60 €/mes (100 % de la PNC entre 12); +30 % por miembro
  adicional, hasta 220 %.
- PNC 2026: 8.803,20 €/año (RDL 3/2026, art. 2.5).

Son aproximaciones para generar etiquetas coherentes; no se muestran como dato legal.

`knows` marca los campos que la persona **no** sabe (`false`): el ciudadano simulado responde
"No sé" a lo que dependa de ellos.

Las etiquetas `gold` y `gold_marks` son las que alcanzaría una entrevista perfecta: el oráculo
evalúa sin los campos que la persona no sabe, así que un requisito que dependa de ellos queda
`unknown` y la ayuda puede salir como `podrias`. Con 15 fichas: 40 `puedes`, 43 `podrias`,
21 `casi` y 346 `no_aplica` (con información completa serían 74 / 0 / 25 / 351).
`eval.oracle.gold_section(..., full_information=True)` da la versión con el perfil completo.
