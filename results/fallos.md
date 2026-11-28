# Fallos analizados: noche (multi, 10 preguntas)

## p000 · es-inss-complemento-ayuda-infancia · falso puedes

Predicho **puedes**, oro **podrias** (multi, 10 preguntas, 10 hechas).

**Conversación**

- *citizen*: estoy sola con mis dos crios, en madrid de alquiler. ¿me toca alguna ayuda?
- *assistant*: ¿Cuántos años tienen tus hijos?
- *citizen*: Uno tiene menos de tres años y el otro es mayor.
- *assistant*: ¿Cuántos años tienes tú?
- *citizen*: Tengo 29 años.
- *assistant*: ¿Cuánto pagas de alquiler al mes?
- *citizen*: Pago 650 euros al mes.
- *assistant*: ¿Cuánto ganaste tú el año pasado en total?
- *citizen*: Gano 500 euros al mes, así que en el año serían unos 6.000 euros.
- *assistant*: ¿Llevas al menos 5 años empadronada en Madrid?
- *citizen*: No, llevo menos de 5 años, solo 3.
- *assistant*: ¿Tienes nacionalidad española o residencia legal en España?
- *citizen*: Tengo residencia legal en España desde hace 3 años.
- *assistant*: ¿Tu hijo mayor va a la escuela, al colegio o al instituto?
- *citizen*: Sí, va al colegio, a Primaria.
- *assistant*: ¿Tu hijo menor de 3 años va a una escuela infantil privada?
- *citizen*: No, no va a ninguna escuela infantil privada.
- *assistant*: ¿Tienes ahorros o bienes (sin contar la vivienda) por más de 26.000 €?
- *citizen*: No, tengo menos.
- *assistant*: ¿Eres administradora de alguna empresa o sociedad en activo?
- *citizen*: No, no tengo ninguna empresa.

**Hechos que vieron los evaluadores**

- `f1` Vive sola con dos hijos
- `f2` Vive de alquiler en Madrid
- `f3` Tiene un hijo menor de 3 años
- `f4` Tiene otro hijo mayor
- `f5` Tiene 29 años
- `f6` Paga 650 € de alquiler al mes
- `f7` Gana 500 € al mes
- `f8` Gana unos 6.000 € al año
- `f9` Lleva 3 años empadronada en Madrid
- `f10` Tiene residencia legal en España desde hace 3 años
- `f11` Su hijo mayor está en Primaria
- `f12` Su hijo menor no va a escuela infantil privada
- `f13` Tiene menos de 26.000 € en ahorros o bienes
- `f14` No es administradora de ninguna empresa

| requisito | predicho | oro | explicación del evaluador |
|---|---|---|---|
| ingresos_300 | yes | unknown | Los ingresos de tu hogar (500 € al mes) está por debajo del límite de 3.521 € al mes, así que cumples este requisito. |
| menores_en_hogar | yes | yes | Cumple este requisito porque vives con dos hijos, uno de los cuales es menor de 3 años y el otro está en Primaria, por lo que ambos son menores de edad. |
| patrimonio_150 | yes | unknown | Tus ahorros y bienes, sin contar tu vivienda, (menos de 26.000 €) está por debajo del límite de 71.306 €, así que cumples este requisito. |

Causa (entrevista / evidencia / evaluador): _por rellenar_

## p003 · es-inss-ingreso-minimo-vital · falso puedes

Predicho **puedes**, oro **podrias** (multi, 10 preguntas, 9 hechas).

**Conversación**

- *citizen*: tengo 72 años, nunca cotice porque trabajaba en casa. ¿me toca alguna ayuda?
- *assistant*: ¿Cuánto dinero entra al mes en tu casa entre todas las personas que viven contigo?
- *citizen*: Nada, no entra ni un euro.
- *assistant*: ¿Vives solo/a o convives con otras personas?
- *citizen*: Vivo solo/a.
- *assistant*: ¿Cuánto tiempo llevas viviendo en España?
- *citizen*: Llevo 40 años viviendo aquí.
- *assistant*: ¿Tienes algún ahorro, cuenta bancaria o propiedad (como un piso o un coche) a tu nombre?
- *citizen*: Tengo una propiedad, es mi piso.
- *assistant*: ¿Eres español/a o tienes la nacionalidad de algún país de la Unión Europea?
- *citizen*: Soy español/a
- *assistant*: ¿Tienes algún hijo o menor de edad viviendo contigo?
- *citizen*: No, vivo solo.
- *assistant*: ¿Tienes alguna discapacidad reconocida o una enfermedad crónica grave?
- *citizen*: No, no tengo ninguna.
- *assistant*: ¿Tienes algún ahorro, cuenta bancaria o propiedad (como un piso o un coche) a tu nombre?
- *citizen*: Tengo un piso a mi nombre y unos 8.000 euros ahorrados.
- *assistant*: ¿Tienes el contrato de la luz a tu nombre y usas la tarifa regulada (PVPC)?
- *citizen*: Sí, el contrato es a mi nombre, pero no uso la tarifa regulada.

**Hechos que vieron los evaluadores**

- `f1` Tiene 72 años
- `f2` Nunca cotizó a la Seguridad Social
- `f3` Ingresos del hogar: 0 € al mes
- `f4` Vive solo/a
- `f5` Lleva 40 años viviendo en España
- `f6` Tiene una propiedad (su piso)
- `f7` Es español/a
- `f8` No tiene hijos ni menores de edad viviendo con él/ella
- `f9` No tiene discapacidad reconocida ni enfermedad crónica grave
- `f10` Tiene 8.000 € ahorrados
- `f11` El contrato de la luz está a su nombre
- `f12` No usa la tarifa regulada (PVPC)

| requisito | predicho | oro | explicación del evaluador |
|---|---|---|---|
| edad_o_unidad_convivencia | yes | yes | Cumples el requisito porque tienes 72 años (más de 23) y vives solo/a, sin formar parte de otra unidad de convivencia. |
| no_administrador_sociedad | yes | yes | Cumples el requisito porque vives solo/a y no has indicado que seas administrador de ninguna empresa, por lo que no hay nadie en tu hogar que lo sea. |
| patrimonio | yes | yes | Tus ahorros y bienes, sin contar tu vivienda, (8.000 €) está por debajo del límite de 26.410 €, así que cumples este requisito. |
| residencia_un_ano | yes | yes | Cumples el requisito porque llevas 40 años viviendo en España, lo que supera con creces el año mínimo exigido de residencia legal y efectiva. |
| vulnerabilidad_ingresos | yes | unknown | Los ingresos de tu hogar (0,00 € al mes) está por debajo del límite de 724 € al mes, así que cumples este requisito. |

Causa (entrevista / evidencia / evaluador): _por rellenar_

## p004 · es-imserso-pnc-incapacidad · falso puedes

Predicho **puedes**, oro **no_aplica** (multi, 10 preguntas, 10 hechas).

**Conversación**

- *citizen*: tengo reconocida una discapacidad, vivo en madrid. ¿me toca alguna ayuda?
- *assistant*: ¿Cuántos años tienes?
- *citizen*: Tengo 22 años.
- *assistant*: ¿Cuánto es el grado de tu discapacidad?
- *citizen*: Tengo un 65%.
- *assistant*: ¿Cuántas personas viven en tu casa?
- *citizen*: Vivimos dos personas.
- *assistant*: ¿Cuánto ganáis al mes entre los dos?
- *citizen*: Entre los dos nos entran unos 2.300 euros al mes.
- *assistant*: ¿Tienes hijos o menores a tu cargo?
- *citizen*: No, no tengo hijos ni menores a mi cargo.
- *assistant*: ¿Vives de alquiler o en propiedad?
- *citizen*: Vivo de alquiler.
- *assistant*: ¿Cuánto pagas de alquiler al mes?
- *citizen*: Pago 650 euros al mes.
- *assistant*: ¿Tienes nacionalidad española o residencia legal en España?
- *citizen*: Tengo residencia legal, llevo 8 años aquí.
- *assistant*: ¿Tienes ahorros o bienes (sin contar la vivienda) por más de 26.000 €?
- *citizen*: No sé, ni idea.
- *assistant*: ¿Estás trabajando ahora mismo o estás en el paro?
- *citizen*: No trabajo ni estoy en el paro.

**Hechos que vieron los evaluadores**

- `f1` Tiene una discapacidad reconocida
- `f2` Vive en Madrid
- `f3` Tiene 22 años
- `f4` Tiene un 65% de discapacidad
- `f5` Viven dos personas en su casa
- `f6` Ingresos del hogar: 2.300 € al mes
- `f7` No tiene hijos ni menores a su cargo
- `f8` Vive de alquiler
- `f9` Paga 650 € de alquiler al mes
- `f10` Tiene residencia legal en España
- `f11` Lleva 8 años en España
- `f12` No sabe si tiene ahorros o bienes por más de 26.000 €
- `f13` No trabaja ni está en el paro

| requisito | predicho | oro | explicación del evaluador |
|---|---|---|---|
| carencia_rentas | yes | no | Tus ingresos (0,00 € al mes) está por debajo del límite de 734 € al mes, así que cumples este requisito. |
| discapacidad_65 | yes | yes | Tienes un 65% de discapacidad reconocida, que es el grado mínimo necesario. |
| edad_18_65 | yes | yes | Tienes 22 años, así que cumples con el requisito de tener entre 18 y 64 años. |
| residencia_5_anos | yes | yes | Llevas 8 años con residencia legal en España, lo que supera el mínimo de 5 años exigido. |

Causa (entrevista / evidencia / evaluador): _por rellenar_

## p010 · es-inss-complemento-ayuda-infancia · falso puedes

Predicho **puedes**, oro **podrias** (multi, 10 preguntas, 10 hechas).

**Conversación**

- *citizen*: estoy sola con mis dos crios, en madrid de alquiler. ¿me toca alguna ayuda?
- *assistant*: ¿Cuántos años tienen tus hijos?
- *citizen*: Uno tiene menos de 3 años y el otro está en la escuela.
- *assistant*: ¿Cuántos años tienes tú?
- *citizen*: Tengo 32 años.
- *assistant*: ¿Cuánto pagas de alquiler al mes?
- *citizen*: Pago 650 euros al mes.
- *assistant*: ¿Cuánto ganáis al mes entre todos los que vivís en casa?
- *citizen*: Yo gano 900 euros al mes y no hay nadie más que gane en casa.
- *assistant*: ¿Llevas al menos 5 años empadronada en Madrid?
- *citizen*: No, llevo solo medio año viviendo aquí.
- *assistant*: ¿Tienes nacionalidad española o residencia legal en España?
- *citizen*: No tengo nacionalidad española, pero tengo residencia legal en España desde hace medio año.
- *assistant*: ¿Tienes ahorros o bienes (sin contar la vivienda) por valor de más de 26.000 €?
- *citizen*: No, no tengo ahorros ni bienes, mi patrimonio neto es cero.
- *assistant*: ¿Tienes contrato de alquiler a tu nombre?
- *citizen*: Sí, el contrato de alquiler está a mi nombre.
- *assistant*: ¿Tienes el contrato de la luz a tu nombre?
- *citizen*: Sí, la luz está a mi nombre.
- *assistant*: ¿Tu hijo que está en la escuela va a un colegio público o concertado?
- *citizen*: No sé, no tengo esa información.

**Hechos que vieron los evaluadores**

- `f1` Vive sola con dos hijos
- `f2` Vive de alquiler en Madrid
- `f3` Un hijo tiene menos de 3 años
- `f4` El otro hijo está en la escuela
- `f5` Tiene 32 años
- `f6` Paga 650 € de alquiler al mes
- `f7` Gana 900 € al mes
- `f8` No hay otros ingresos en el hogar
- `f9` Lleva solo medio año empadronada en Madrid
- `f10` Tiene residencia legal en España desde hace medio año
- `f11` No tiene ahorros ni bienes
- `f12` Su patrimonio neto es cero
- `f13` El contrato de alquiler está a su nombre
- `f14` El contrato de la luz está a su nombre
- `f15` No sabe si el hijo que está en la escuela va a un colegio público o concertado

| requisito | predicho | oro | explicación del evaluador |
|---|---|---|---|
| ingresos_300 | yes | unknown | Los ingresos de tu hogar (900 € al mes) está por debajo del límite de 3.521 € al mes, así que cumples este requisito. |
| menores_en_hogar | yes | yes | Cumple el requisito porque vives con dos hijos, uno de los cuales tiene menos de 3 años y el otro está en la escuela, por lo que ambos son menores de edad. |
| patrimonio_150 | yes | yes | Tus ahorros y bienes, sin contar tu vivienda, (0,00 €) está por debajo del límite de 71.306 €, así que cumples este requisito. |

Causa (entrevista / evidencia / evaluador): _por rellenar_

## p013 · es-inss-ingreso-minimo-vital · falso puedes

Predicho **puedes**, oro **podrias** (multi, 10 preguntas, 10 hechas).

**Conversación**

- *citizen*: tengo 65 años, nunca cotice porque trabajaba en casa. ¿me toca alguna ayuda?
- *assistant*: ¿Cuánto dinero entra al mes en tu casa entre todos los que vivís?
- *citizen*: No entra nada, ni idea de donde sacarlo.
- *assistant*: ¿Vives solo o hay otras personas en tu casa?
- *citizen*: Vivo solo, no hay nadie más en casa.
- *assistant*: ¿Cuánto tiempo llevas viviendo en España?
- *citizen*: Llevo 40 años viviendo aquí, ni idea de si eso cuenta como mucho o poco.
- *assistant*: ¿Tienes algún ahorro, cuenta bancaria o propiedad a tu nombre?
- *citizen*: Tengo una cuenta con algo de dinero ahorrado, unos 2000 euros, y mi casa es mía.
- *assistant*: ¿Tienes algún problema de salud o discapacidad reconocida?
- *citizen*: No, estoy bien, no tengo ninguna discapacidad ni nada de eso.
- *assistant*: ¿Tienes hijos o nietos menores de edad viviendo contigo?
- *citizen*: No, vivo solo.
- *assistant*: ¿Tienes la nacionalidad española o eres de otro país de la Unión Europea?
- *citizen*: No sé, ni idea.
- *assistant*: ¿Tienes el DNI o el pasaporte?
- *citizen*: Sí, tengo DNI
- *assistant*: ¿Dónde vives? ¿En qué barrio o municipio de Madrid?
- *citizen*: Vivo en Madrid, pero no sé decirte el barrio exacto.
- *assistant*: ¿Tienes la luz contratada a tu nombre y con la tarifa regulada (PVPC)?
- *citizen*: La luz está a mi nombre, pero no sé qué es eso de la tarifa regulada, ni idea.

**Hechos que vieron los evaluadores**

- `f1` Tiene 65 años
- `f2` Nunca cotizó a la Seguridad Social
- `f3` No tiene ingresos mensuales
- `f4` Vive solo
- `f5` Lleva 40 años viviendo en España
- `f6` Tiene 2.000 € ahorrados
- `f7` Es propietario de su vivienda
- `f8` No tiene problemas de salud ni discapacidad reconocida
- `f9` No tiene hijos ni menores a cargo
- `f10` No sabe si tiene nacionalidad española o de la UE
- `f11` Tiene DNI
- `f12` Vive en Madrid
- `f13` La luz está a su nombre
- `f14` No sabe si tiene tarifa regulada (PVPC)

| requisito | predicho | oro | explicación del evaluador |
|---|---|---|---|
| edad_o_unidad_convivencia | yes | yes | Cumples el requisito porque tienes 65 años (más de 23) y vives solo, sin pareja de hecho ni matrimonio. |
| no_administrador_sociedad | yes | yes | Como vives solo y no has indicado ser administrador de ninguna empresa, cumples el requisito de no tener administradores de sociedades en tu hogar. |
| patrimonio | yes | yes | Tus ahorros y bienes, sin contar tu vivienda, (2.000 €) está por debajo del límite de 26.410 €, así que cumples este requisito. |
| residencia_un_ano | yes | yes | Llevas 40 años viviendo en España, lo que supera con creces el año de residencia legal y efectiva que exige la ley. |
| vulnerabilidad_ingresos | yes | unknown | Los ingresos de tu hogar (0,00 € al mes) está por debajo del límite de 724 € al mes, así que cumples este requisito. |

Causa (entrevista / evidencia / evaluador): _por rellenar_
