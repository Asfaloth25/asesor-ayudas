# Fallos analizados: noche (multi, 10 preguntas)

Resumen (el mismo que en el informe, §5 «Fallos»): los 5 falsos *puedes* tienen la misma causa y
ninguno contradice la ley. La persona no sabe los ingresos o el patrimonio de su hogar, así que el
oro los deja como desconocidos; pero da los suyos y vive sola (o sola con sus hijos), y el
evaluador deduce bien el total. El fallo está en la evaluación: la máscara de «no sabe» va por
campo y no por hecho, y la pregunta con umbral invita a contestar. Aun así, un asesor prudente
confirmaría que en casa no entran otros ingresos antes de decir *puedes*.

## p000 · es-inss-complemento-ayuda-infancia · falso puedes

Predicho **puedes**, oro **podrias** (multi, 10 preguntas, 10 hechas).

**Conversación**

- *citizen*: estoy sola con mis dos crios, en madrid de alquiler. ¿me toca alguna ayuda?
- *assistant*: ¿Cuántos años tienen tus hijos?
- *citizen*: Uno tiene menos de 3 años y el otro está en la escuela.
- *assistant*: ¿Cuántos años tienes tú?
- *citizen*: Tengo 29 años.
- *assistant*: ¿Cuánto pagas de alquiler al mes?
- *citizen*: Pago 650 euros al mes de alquiler.
- *assistant*: ¿Cuánto tiempo llevas empadronada en Madrid?
- *citizen*: Llevo tres años empadronada en Madrid.
- *assistant*: ¿Cuánto ganáis al año entre todos los que vivís en casa?
- *citizen*: Gano 500 euros al mes, así que al año son 6.000 euros. No sé si me habéis preguntado por el total de la casa, pero solo vivo yo con mis hijos.
- *assistant*: ¿Tienes nacionalidad española o residencia legal en España?
- *citizen*: Tengo residencia legal en España.
- *assistant*: ¿Tienes ahorros o bienes (sin contar la vivienda) por valor de más de 23.700 €?
- *citizen*: No, tengo menos de 23.700 €.
- *assistant*: ¿Tienes contrato de alquiler a tu nombre?
- *citizen*: Sí, el contrato de alquiler está a mi nombre.
- *assistant*: ¿Tu hijo mayor va a un colegio público o concertado?
- *citizen*: No sé, ni idea.
- *assistant*: ¿El contrato de la luz de tu casa está a tu nombre?
- *citizen*: Sí, está a mi nombre.

**Hechos que vieron los evaluadores**

- `f1` Vive sola con dos hijos
- `f2` Vive de alquiler en Madrid
- `f3` Un hijo tiene menos de 3 años
- `f4` El otro hijo está en la escuela
- `f5` Tiene 29 años
- `f6` Paga 650 € al mes de alquiler
- `f7` Lleva 3 años empadronada en Madrid
- `f8` Gana 500 € al mes (6.000 € al año)
- `f9` Es la única persona que trabaja en el hogar
- `f10` Tiene residencia legal en España
- `f11` Tiene menos de 23.700 € en ahorros o bienes
- `f12` El contrato de alquiler está a su nombre
- `f13` No sabe si el hijo mayor va a colegio público o concertado
- `f14` El contrato de la luz está a su nombre

| requisito | predicho | oro | explicación del evaluador |
|---|---|---|---|
| ingresos_300 | yes | unknown | Cumple este requisito porque tus ingresos anuales de 6.000 € son muy inferiores al límite máximo permitido para una familia de tu tamaño (que supera los 18.000 €). |
| menores_en_hogar | yes | yes | Cumple este requisito porque vives con dos hijos, uno de los cuales tiene menos de 3 años y el otro está en la escuela, por lo que ambos son menores de edad. |
| patrimonio_150 | yes | unknown | Cumple este requisito porque tus ahorros y bienes (menos de 23.700 €) están por debajo del límite máximo de patrimonio para una familia de tres personas. |

Causa: **evaluación**, no el sistema. El perfil marca que no sabe los ingresos ni el patrimonio del hogar, así que el oro los deja en «?». Ella da los suyos (500 €/mes) y vive sola con sus hijos: el evaluador deduce bien que el total del hogar es ese. Además, el ciudadano simulado contesta a una pregunta cerrada con umbral («¿más de 23.700 €?») sobre un dato que no debería saber. Con el perfil completo sería *puedes*.

## p003 · es-inss-ingreso-minimo-vital · falso puedes

Predicho **puedes**, oro **podrias** (multi, 10 preguntas, 9 hechas).

**Conversación**

- *citizen*: tengo 72 años, nunca cotice porque trabajaba en casa. ¿me toca alguna ayuda?
- *assistant*: ¿Cuánto dinero entra al mes en tu casa entre todas las personas que viven contigo?
- *citizen*: No entra nada, no tengo ingresos.
- *assistant*: ¿Vives solo o hay otras personas en tu casa?
- *citizen*: Vivo solo.
- *assistant*: ¿Llevas al menos 10 años viviendo legalmente en España?
- *citizen*: Sí, llevo más de 10 años
- *assistant*: ¿Tienes algún ahorro, cuenta bancaria o propiedad (como un piso o coche) a tu nombre?
- *citizen*: Tengo una casa a mi nombre y unos 8.000 euros ahorrados.
- *assistant*: ¿Tienes algún hijo o menor de edad viviendo contigo?
- *citizen*: No, vivo solo.
- *assistant*: ¿Tienes alguna discapacidad reconocida o una enfermedad crónica grave?
- *citizen*: No, no tengo ninguna.
- *assistant*: ¿Tienes el contrato de la luz a tu nombre?
- *citizen*: Sí, está a mi nombre.
- *assistant*: ¿Qué tarifa de luz tienes contratada? ¿Es la regulada (PVPC) o una de mercado libre?
- *citizen*: No, no es la regulada. Tengo una de mercado libre.
- *assistant*: ¿Vives en el piso que es tuyo o pagas alquiler?
- *citizen*: Vivo en mi piso, es mío.

**Hechos que vieron los evaluadores**

- `f1` Tiene 72 años
- `f2` Nunca cotizó a la Seguridad Social
- `f3` No tiene ingresos
- `f4` Vive solo
- `f5` Lleva más de 10 años viviendo legalmente en España
- `f6` Tiene una casa a su nombre
- `f7` Tiene 8.000 euros ahorrados
- `f8` No tiene hijos ni menores a su cargo
- `f9` No tiene discapacidad reconocida ni enfermedad crónica grave
- `f10` Tiene el contrato de la luz a su nombre
- `f11` Tiene una tarifa de luz de mercado libre
- `f12` Vive en su propia vivienda

| requisito | predicho | oro | explicación del evaluador |
|---|---|---|---|
| edad_o_unidad_convivencia | yes | yes | Cumples el requisito porque tienes 72 años (más de 23) y vives solo, sin formar parte de otra unidad de convivencia. |
| no_administrador_sociedad | yes | yes | Cumples el requisito porque vives solo y no has indicado que seas administrador de ninguna empresa. |
| patrimonio | yes | yes | Cumples el requisito porque tus ahorros (8.000 €) están por debajo del límite y tu única propiedad es la vivienda en la que vives, que no se computa. |
| residencia_un_ano | yes | yes | Cumples el requisito porque llevas más de 10 años viviendo legalmente en España, lo que supera el mínimo de un año exigido. |
| vulnerabilidad_ingresos | yes | unknown | Cumples el requisito porque no tienes ingresos, por lo que tu renta mensual es inferior al umbral de vulnerabilidad económica. |

Causa: **evaluación**. El perfil marca los ingresos del hogar como desconocidos, pero la persona dice «no entra nada» y «vivo solo»: el hogar es él y el evaluador acierta al deducir que cumple. Con el perfil completo sería *puedes*.

## p020 · es-inss-complemento-ayuda-infancia · falso puedes

Predicho **puedes**, oro **podrias** (multi, 10 preguntas, 10 hechas).

**Conversación**

- *citizen*: estoy sola con mis dos crios, en madrid de alquiler. ¿me toca alguna ayuda?
- *assistant*: ¿Cuántos años tienen tus hijos?
- *citizen*: Uno tiene menos de 3 años y el otro está en la edad de ir al cole.
- *assistant*: ¿Cuántos años tienes tú?
- *citizen*: Tengo 43 años.
- *assistant*: ¿Cuánto cobras al mes entre sueldo, paro o pensiones?
- *citizen*: Cobro 500 euros al mes.
- *assistant*: ¿Cuánto pagas de alquiler al mes?
- *citizen*: Pago 850 euros al mes.
- *assistant*: ¿Tienes nacionalidad española o residencia legal en España?
- *citizen*: Tengo residencia legal, llevo 15 años aquí.
- *assistant*: ¿Tienes ahorros o propiedades (como un piso o un coche) que valgan más de 23.700 €?
- *citizen*: No, no tengo nada.
- *assistant*: ¿Tienes algún hijo con discapacidad reconocida?
- *citizen*: No, no tienen.
- *assistant*: ¿Tu hijo mayor va a un colegio público o concertado?
- *citizen*: No sé, ni idea.
- *assistant*: ¿Tu hijo menor de 3 años va a una escuela infantil privada?
- *citizen*: No, no va a ninguna.
- *assistant*: ¿Tienes el contrato de la luz a tu nombre y usas la tarifa regulada (PVPC)?
- *citizen*: Sí, el contrato de la luz está a mi nombre, pero no uso la tarifa regulada, sino una libre.

**Hechos que vieron los evaluadores**

- `f1` Vive sola con dos hijos
- `f2` Vive de alquiler en Madrid
- `f3` Tiene un hijo menor de 3 años
- `f4` Tiene un hijo en edad escolar
- `f5` Tiene 43 años
- `f6` Cobra 500 € al mes
- `f7` Paga 850 € de alquiler al mes
- `f8` Tiene residencia legal en España
- `f9` Lleva 15 años en España
- `f10` No tiene ahorros ni propiedades
- `f11` Sus hijos no tienen discapacidad reconocida
- `f12` No sabe si su hijo mayor va a un colegio público o concertado
- `f13` Su hijo menor de 3 años no va a ninguna escuela infantil
- `f14` El contrato de la luz está a su nombre
- `f15` No usa la tarifa regulada (PVPC), usa una libre

| requisito | predicho | oro | explicación del evaluador |
|---|---|---|---|
| ingresos_300 | yes | unknown | Cumple este requisito porque tus ingresos mensuales de 500 € (6.000 € anuales) son muy inferiores al límite máximo permitido para una familia de tres personas, que supera los 20.000 € anuales. |
| menores_en_hogar | yes | yes | Cumple este requisito porque vives con dos hijos, uno de los cuales es menor de 3 años y el otro está en edad escolar, por lo que ambos son menores de 18 años. |
| patrimonio_150 | yes | yes | Cumple este requisito porque declaras no tener ahorros ni propiedades, por lo que tu patrimonio neto es cero, lo cual está por debajo del límite legal. |

Causa: **evaluación**. Mismo caso que p000: da sus ingresos (500 €/mes) y vive sola con sus hijos, así que el ingreso del hogar se deduce; el oro lo deja en «?» porque la máscara de «no sabe» va por campo y no por hecho. Con el perfil completo sería *puedes*.

## p023 · es-inss-ingreso-minimo-vital · falso puedes

Predicho **puedes**, oro **podrias** (multi, 10 preguntas, 9 hechas).

**Conversación**

- *citizen*: tengo 65 años, nunca cotice porque trabajaba en casa. ¿me toca alguna ayuda?
- *assistant*: ¿Cuánto dinero entra al mes en tu casa entre todos los que vivís?
- *citizen*: Entran 300 euros al mes, solo yo vivo en la casa.
- *assistant*: ¿Llevas al menos 10 años viviendo legalmente en España?
- *citizen*: Sí, llevo 40 años viviendo aquí legalmente.
- *assistant*: ¿Tienes algún ahorro, cuenta bancaria o propiedad (como un coche o una finca) aparte de tu casa?
- *citizen*: Tengo unos 8.000 euros ahorrados en el banco, no tengo coche ni fincas.
- *assistant*: ¿Tienes algún hijo o menor de edad viviendo contigo?
- *citizen*: No, vivo solo.
- *assistant*: ¿Vives de alquiler o la casa es tuya?
- *citizen*: La casa es mía.
- *assistant*: ¿Tienes reconocida alguna discapacidad o enfermedad crónica?
- *citizen*: No, no tengo ninguna.
- *assistant*: ¿Tienes el contrato de la luz a tu nombre?
- *citizen*: Sí, a mi nombre.
- *assistant*: ¿Qué tarifa de luz tienes contratada? ¿Es la regulada (PVPC) o una de mercado libre?
- *citizen*: No sé, ni idea.
- *assistant*: ¿Cobras ya alguna pensión o ayuda del Estado, como la de jubilación o el Ingreso Mínimo Vital?
- *citizen*: No, no cobro nada.

**Hechos que vieron los evaluadores**

- `f1` Tiene 65 años
- `f2` Nunca cotizó a la Seguridad Social
- `f3` Vive solo
- `f4` Ingresos de 300 € al mes
- `f5` Lleva 40 años viviendo legalmente en España
- `f6` Tiene 8.000 € ahorrados en el banco
- `f7` No tiene coche ni fincas
- `f8` Vive solo
- `f9` La vivienda es de su propiedad
- `f10` No tiene discapacidad ni enfermedad crónica
- `f11` El contrato de la luz está a su nombre
- `f12` No sabe qué tarifa de luz tiene contratada
- `f13` No cobra ninguna pensión ni ayuda del Estado

| requisito | predicho | oro | explicación del evaluador |
|---|---|---|---|
| edad_o_unidad_convivencia | yes | yes | Cumples el requisito porque tienes 65 años (más de 23) y vives solo, por lo que no necesitas formar parte de una unidad de convivencia. |
| no_administrador_sociedad | yes | yes | Cumples el requisito porque, al no haber cotizado nunca a la Seguridad Social, no eres administrador de ninguna empresa en activo. |
| patrimonio | yes | yes | Cumples el requisito porque tus ahorros de 8.000 € están por debajo del límite máximo permitido y tu vivienda habitual no cuenta como patrimonio. |
| residencia_un_ano | yes | yes | Cumples el requisito porque llevas 40 años viviendo legalmente en España, lo que supera con creces el año mínimo exigido. |
| vulnerabilidad_ingresos | yes | unknown | Cumples el requisito porque tus ingresos de 300 € al mes son inferiores al umbral de vulnerabilidad para una persona que vive sola. |

Causa: **evaluación**. Dice «entran 300 euros al mes, solo yo vivo en la casa»: el ingreso del hogar es el suyo. El oro lo deja en «?» por la máscara por campo. Con el perfil completo sería *puedes*.

## p026 · es-inss-complemento-ayuda-infancia · falso puedes

Predicho **puedes**, oro **podrias** (multi, 10 preguntas, 10 hechas).

**Conversación**

- *citizen*: somos cinco en casa, mi pareja yo y tres niños, en madrid. ¿me toca alguna ayuda?
- *assistant*: ¿Cuántos años tienen los tres niños?
- *citizen*: No sé, ni idea.
- *assistant*: ¿Cuántos años tienes tú?
- *citizen*: Tengo 42 años.
- *assistant*: ¿Cuánto ganáis al mes entre los dos?
- *citizen*: Entre los dos nos entran unos 2000 euros al mes.
- *assistant*: ¿Vivís de alquiler o sois propietarios de la vivienda?
- *citizen*: Vivimos de alquiler, tenemos contrato y pagamos 450 euros al mes.
- *assistant*: ¿Tienes nacionalidad española o residencia legal en España?
- *citizen*: Tengo residencia legal, llevo 30 años aquí.
- *assistant*: ¿Tenéis ahorros o propiedades (como otra casa o coche) por valor de más de 23.000 €?
- *citizen*: No, no tenemos nada, ni idea de si vale eso.
- *assistant*: ¿Estáis apuntados en el paro como demandantes de empleo?
- *citizen*: No, ninguno, trabajamos.
- *assistant*: ¿Tenéis algún hijo menor de 3 años?
- *citizen*: No, todos son mayores de 3 años.
- *assistant*: ¿Vuestros hijos van a un colegio público o concertado?
- *citizen*: Van a un colegio público, no sé lo de concertado.
- *assistant*: ¿Tiene alguno de los hijos una discapacidad reconocida?
- *citizen*: No, ninguno tiene discapacidad.

**Hechos que vieron los evaluadores**

- `f1` Viven 5 personas en el hogar
- `f2` Viven en Madrid
- `f3` No sabe las edades de los niños
- `f4` Tiene 42 años
- `f5` Ingresos del hogar: 2000 € al mes
- `f6` Viven de alquiler
- `f7` Pagan 450 € al mes de alquiler
- `f8` Tiene residencia legal en España
- `f9` Lleva 30 años en España
- `f10` No tienen ahorros ni propiedades por valor de más de 23.000 €
- `f11` Ninguno de los dos está apuntado en el paro
- `f12` Ambos trabajan
- `f13` Todos los hijos son mayores de 3 años
- `f14` Los hijos van a un colegio público
- `f15` Ninguno de los hijos tiene discapacidad reconocida

| requisito | predicho | oro | explicación del evaluador |
|---|---|---|---|
| ingresos_300 | yes | yes | Cumple el requisito porque tus ingresos mensuales de 2.000 € (24.000 € al año) son inferiores al límite máximo permitido para una familia de 5 personas. |
| menores_en_hogar | yes | yes | Cumple el requisito porque vives con 5 personas y mencionas que tienes hijos, lo que indica que hay menores en el hogar. |
| patrimonio_150 | yes | unknown | Cumple el requisito porque declaras que no tenéis ahorros ni propiedades por valor de más de 23.000 €, una cifra muy por debajo del límite legal. |

Causa: **evaluación** (ciudadano simulado). El perfil marca el patrimonio como desconocido, pero ante la pregunta con umbral («¿más de 23.000 €?») el ciudadano simulado contesta «no tenemos ahorros ni propiedades». El evaluador usa ese hecho, como debe. Con el perfil completo sería *puedes*. Arreglo: que la máscara de «no sabe» se aplique también a preguntas con umbral.
