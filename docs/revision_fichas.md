# Revisión automática de las fichas

51 requisitos: **40 literales**, **0 con problemas**, 11 sin comprobar.
Generado con `uv run python scripts/verify_cards.py --out docs/revision_fichas.md`.
Que un requisito sea literal no lo da por revisado: falta comprobar que el texto llano y
el oráculo dicen lo mismo que la ley.

| | ficha · requisito | detalle |
|---|---|---|
| ? | cam-ayuda-natalidad-menores-30 · gestacion_nacimiento_adopcion | sin comprobar: `bocm-20211227-25-art-5` no es del BOE (https://www.bocm.es/boletin/CM_Orden_BOCM/2021/12/27/BOCM-20211227-25.PDF) |
| ? | cam-ayuda-natalidad-menores-30 · residencia_legal | sin comprobar: `bocm-20211227-25-art-6` no es del BOE (https://www.bocm.es/boletin/CM_Orden_BOCM/2021/12/27/BOCM-20211227-25.PDF) |
| ? | cam-ayuda-natalidad-menores-30 · edad_hasta_30 | sin comprobar: `bocm-20211227-25-art-6` no es del BOE (https://www.bocm.es/boletin/CM_Orden_BOCM/2021/12/27/BOCM-20211227-25.PDF) |
| ? | cam-ayuda-natalidad-menores-30 · empadronamiento_cinco_anos | sin comprobar: `bocm-20220223-13` no es del BOE (https://www.bocm.es/boletin/CM_Orden_BOCM/2022/02/23/BOCM-20220223-13.PDF) |
| ? | cam-ayuda-natalidad-menores-30 · limite_renta | sin comprobar: `bocm-20211227-25-art-6` no es del BOE (https://www.bocm.es/boletin/CM_Orden_BOCM/2021/12/27/BOCM-20211227-25.PDF) |
| ? | cam-becas-comedor-escolar · alumno_centro_sostenido | sin comprobar: `bocm-20240425-37-art-4` no es del BOE (https://www.bocm.es/boletin/CM_Orden_BOCM/2024/04/25/BOCM-20240425-37.PDF) |
| ? | cam-becas-comedor-escolar · plaza_comedor | sin comprobar: `bocm-20240425-37-art-5` no es del BOE (https://www.bocm.es/boletin/CM_Orden_BOCM/2024/04/25/BOCM-20240425-37.PDF) |
| ? | cam-becas-comedor-escolar · situacion_familiar | sin comprobar: `bocm-20240425-37-art-5` no es del BOE (https://www.bocm.es/boletin/CM_Orden_BOCM/2024/04/25/BOCM-20240425-37.PDF) |
| ? | cam-becas-infantil-primer-ciclo · hijo_menor_tres_anos | sin comprobar: `bocm-20260518-39` no es del BOE (https://bocm.es/boletin/CM_Orden_BOCM/2026/05/18/BOCM-20260518-39.PDF) |
| ? | cam-becas-infantil-primer-ciclo · escuela_infantil_privada | sin comprobar: `bocm-20260518-39` no es del BOE (https://bocm.es/boletin/CM_Orden_BOCM/2026/05/18/BOCM-20260518-39.PDF) |
| ? | cam-becas-infantil-primer-ciclo · renta_per_capita | sin comprobar: `bocm-20260518-39` no es del BOE (https://bocm.es/boletin/CM_Orden_BOCM/2026/05/18/BOCM-20260518-39.PDF) |
| ✓ | cam-renta-minima-insercion · residencia_comunidad_madrid | literal en `boe-ley15-2001-cam-art-6` (versión 20121229) |
| ✓ | cam-renta-minima-insercion · edad | literal en `boe-ley15-2001-cam-art-6` (versión 20121229) |
| ✓ | cam-renta-minima-insercion · carencia_recursos | literal en `boe-ley15-2001-cam-art-8` (versión 20121229) |
| ✓ | cam-renta-minima-insercion · pedir_antes_otras_prestaciones | literal en `boe-ley15-2001-cam-art-6` (versión 20121229) |
| ✓ | es-aeat-deduccion-maternidad · hijo_menor_tres_anos | literal en `boe-lirpf-art-81` (versión 20221224) |
| ✓ | es-aeat-deduccion-maternidad · alta_o_desempleo | literal en `boe-lirpf-art-81` (versión 20221224) |
| ✓ | es-bono-alquiler-joven · edad_hasta_35 | literal en `boe-rd42-2022-art-6` (versión 20220119) |
| ✓ | es-bono-alquiler-joven · contrato_alquiler | literal en `boe-rd42-2022-art-6` (versión 20220119) |
| ✓ | es-bono-alquiler-joven · ingresos_regulares_hasta_3_iprem | literal en `boe-rd42-2022-art-6` (versión 20220119) |
| ✓ | es-bono-alquiler-joven · alquiler_maximo | literal en `boe-rd42-2022-art-8` (versión 20220119) |
| ✓ | es-bono-alquiler-joven · no_propietario | literal en `boe-rd42-2022-art-6` (versión 20220119) |
| ✓ | es-bono-social-electrico · titular_suministro | literal en `boe-rd897-2017-art-3` (versión 20241031) |
| ✓ | es-bono-social-electrico · tarifa_pvpc | literal en `boe-rd897-2017-art-3` (versión 20241031) |
| ✓ | es-bono-social-electrico · requisito_economico_o_social | literal en `boe-rd897-2017-art-3` (versión 20241031) |
| ✓ | es-bono-social-termico · beneficiario_bono_electrico | literal en `boe-rdl15-2018-art-8` (versión 20181006) |
| ✓ | es-imserso-pnc-incapacidad · edad_18_65 | literal en `boe-lgss-art-363` (versión 20261003) |
| ✓ | es-imserso-pnc-incapacidad · residencia_5_anos | literal en `boe-lgss-art-363` (versión 20261003) |
| ✓ | es-imserso-pnc-incapacidad · discapacidad_65 | literal en `boe-lgss-art-363` (versión 20261003) |
| ✓ | es-imserso-pnc-incapacidad · carencia_rentas | literal en `boe-lgss-art-363` (versión 20261003) |
| ✓ | es-imserso-pnc-jubilacion · edad_65 | literal en `boe-lgss-art-369` (versión 20151031) |
| ✓ | es-imserso-pnc-jubilacion · carencia_rentas | literal en `boe-lgss-art-369` (versión 20151031) |
| ✓ | es-imserso-pnc-jubilacion · residencia_10_anos | literal en `boe-lgss-art-369` (versión 20151031) |
| ✓ | es-inss-asignacion-hijo-discapacidad · residencia_legal | literal en `boe-lgss-art-352` (versión 20230317) |
| ✓ | es-inss-asignacion-hijo-discapacidad · hijo_con_discapacidad_a_cargo | literal en `boe-lgss-art-352` (versión 20230317) |
| ✓ | es-inss-asignacion-hijo-discapacidad · sin_otra_prestacion_igual | literal en `boe-lgss-art-352` (versión 20230317) |
| ✓ | es-inss-complemento-ayuda-infancia · menores_en_hogar | literal en `boe-imv-art-11` (versión 20211221) |
| ✓ | es-inss-complemento-ayuda-infancia · ingresos_300 | literal en `boe-imv-art-11` (versión 20211221) |
| ✓ | es-inss-complemento-ayuda-infancia · patrimonio_150 | literal en `boe-imv-art-11` (versión 20211221) |
| ✓ | es-inss-ingreso-minimo-vital · edad_o_unidad_convivencia | literal en `boe-imv-art-4` (versión 20240522) |
| ✓ | es-inss-ingreso-minimo-vital · residencia_un_ano | literal en `boe-imv-art-10` (versión 20260409) |
| ✓ | es-inss-ingreso-minimo-vital · vulnerabilidad_ingresos | literal en `boe-imv-art-11` (versión 20211221) |
| ✓ | es-inss-ingreso-minimo-vital · patrimonio | literal en `boe-imv-art-11` (versión 20211221) |
| ✓ | es-inss-ingreso-minimo-vital · no_administrador_sociedad | literal en `boe-imv-art-11` (versión 20211221) |
| ✓ | es-sepe-prestacion-desempleo · cotizacion_minima | literal en `boe-lgss-art-266` (versión 20230301) |
| ✓ | es-sepe-prestacion-desempleo · situacion_legal_desempleo | literal en `boe-lgss-art-266` (versión 20230301) |
| ✓ | es-sepe-prestacion-desempleo · menor_edad_jubilacion | literal en `boe-lgss-art-266` (versión 20230301) |
| ✓ | es-sepe-prestacion-desempleo · inscrito_demandante | literal en `boe-lgss-art-266` (versión 20230301) |
| ✓ | es-sepe-subsidio-desempleo · situacion_de_acceso | literal en `boe-lgss-art-274` (versión 20240522) |
| ✓ | es-sepe-subsidio-desempleo · carencia_rentas | literal en `boe-lgss-art-275` (versión 20240522) |
| ✓ | es-sepe-subsidio-desempleo · inscrito_demandante | literal en `boe-lgss-art-274` (versión 20240522) |
