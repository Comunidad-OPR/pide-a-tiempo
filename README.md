<picture><source media="(max-width: 600px)" srcset="arte/pide-a-tiempo-portada-cel.webp"><img src="arte/pide-a-tiempo-portada.webp" width="100%" alt="Pide a tiempo, skill gratis de OPR Solutions: qué pedir, cuánto y qué día. En Florería Jacaranda quedan 42 anturios y se pide al llegar a 48: 5 cajas, 100 tallos, 900 pesos, llega el viernes 15."></picture>

<p align="center">
  <a href="#instálala-en-claude"><img src="arte/boton-descargar-azul.webp" height="52" alt="Instalar en Claude"></a>
  <a href="#úsala-en-chatgpt"><img src="arte/boton-copiar.webp" height="52" alt="Usar en ChatGPT"></a>
</p>

<p align="center">Gratis. No necesitas cuenta de GitHub ni saber programar.</p>
<p align="center"><sub>Proyecto independiente de OPR Solutions. No está afiliado a Anthropic ni a OpenAI, ni respaldado por ellos.</sub></p>

**Le das tus ventas y lo que tienes, y te dice qué pedir, cuánto y qué día, para que no se te acabe lo que más vendes. Con los mismos archivos encuentra lo que ya no se vende.**

Normalmente pides cuando ves que queda poquito, y mientras llega el pedido sigues vendiendo. Por eso el momento de pedir no se ve en la repisa: depende de cuánto vendes y de cuánto tarda tu proveedor. Con un producto lo haces de memoria, pero con cien ya no.

<picture><source media="(max-width: 600px)" srcset="arte/pide-a-tiempo-que-hace-cel.webp"><img src="arte/pide-a-tiempo-que-hace.webp" width="100%" alt="Subes tus ventas y existencias y te dice qué pedir: 92 de croqueta adulto, 180 de premios y 31 de croqueta cachorro. También encuentra 7,910 pesos parados."></picture>

## Instálala en Claude

<picture><source media="(max-width: 600px)" srcset="arte/pide-a-tiempo-instala-cel.webp"><img src="arte/pide-a-tiempo-instala.webp" width="100%" alt="Tres pasos: descarga el ZIP, prende Code execution and file creation y súbela en Plugins, Add, Upload plugin."></picture>

1. [Descarga el ZIP](https://github.com/Comunidad-OPR/pide-a-tiempo/releases/latest/download/pide-a-tiempo.zip) y no lo descomprimas.
2. Entra a [claude.ai](https://claude.ai) desde tu computadora. En **Settings > Capabilities**, prende **Code execution and file creation** (en algunas cuentas se llama **Create and edit files**).
3. Abre **Plugins > Add > Upload plugin** y sube el ZIP. Si tu menú dice **Customize**, entra a **Skills**, toca **+**, **Create skill** y **Upload a skill**.

Luego abre un chat, sube tus ventas y tus existencias, y escribe:

```
Usa la skill pide-a-tiempo y dime qué tengo que pedir esta semana.
```

Hacen falta dos archivos. En **ventas**, la fecha, el producto y la cantidad, de preferencia de cuatro meses. En **existencias**, el producto, cuánto tienes y cuántos días tarda en llegar. Si agregas costo, piezas por caja o lo que viene en camino, también lo usa.

¿Quieres probarla con datos inventados? Descarga estas [ventas](ejemplos/ventas-por-producto.csv) y estas [existencias](ejemplos/existencias.csv).

## Úsala en ChatGPT

Ahí no se instala. [Descarga el ZIP](https://github.com/Comunidad-OPR/pide-a-tiempo/releases/latest/download/pide-a-tiempo.zip), súbelo a un chat nuevo junto con tus ventas y tus existencias, y escribe:

```
Abre este ZIP, lee SKILL.md y sigue sus instrucciones. Dime qué tengo que pedir esta semana.
```

La probamos así en el plan Go el 26 de diciembre de 2026 y dio las mismas cantidades que en Claude.

## Qué te entrega

Con esos archivos de ejemplo, contado al 19 de diciembre:

| Producto | Tienes | Te alcanza para | Pide cuando te queden | Cuánto pedir |
|---|---|---|---|---|
| Croqueta adulto 20 kg | 14 | 5 días y tarda 6 | 25 | **92, ya** |
| Premios de res 200 g | 31 | 6 días y tarda 9 | 54 | **180, ya** |
| Croqueta cachorro 10 kg | 26 | 20 días | 17 | 31, esta semana |
| Correa retráctil | 11 | 30 días | 9 | 12, esta semana |

También te dice cuánto dinero necesitas para lo urgente y te deja [un Excel](ejemplos/que-pedir.xlsx).

**Y si le preguntas qué ya no se vende**, encuentra $7,910 en dos productos:

| Producto | Cuántos hay | Última venta | Días sin venderse | Dinero ahí |
|---|---|---|---|---|
| Transportadora grande | 5 | 11 ago | 130 | $4,400 |
| Cama mediana azul | 9 | 22 jul | 150 | $3,510 |

Te propone una salida para cada uno: cambiarlo con el proveedor, venderlo junto con algo que sí sale, bajarle el precio o ya no pedirlo. También queda en [un Excel](ejemplos/dinero-parado.xlsx).

## Cómo lo decide

<picture><source media="(max-width: 600px)" srcset="arte/pide-a-tiempo-decide-cel.webp"><img src="arte/pide-a-tiempo-decide.webp" width="100%" alt="Si tu proveedor tarda 6 días, busca los 6 días en que más vendiste. Fueron 25 bultos, así que con 14 ya vas tarde."></picture>

- **Pide cuando te queden:** lo más que has vendido en los días que tarda tu proveedor. Si tarda seis, busca los seis días seguidos en que más vendiste.
- **Cuánto pedir:** lo que falta para llegar a ese punto, más treinta días de venta normal. Lo redondea a cajas completas.
- **Parado:** 90 días o más sin una sola venta. **De más:** sí se vende, pero tienes para más de cuatro meses. Puedes cambiar los dos.
- **Temporada:** lo que vendiste el año pasado, más lo que has crecido, menos lo que ya tienes. Si se te acabó antes, lo ajusta.

La cuenta la hace un programa incluido en la skill, así que con los mismos datos sale igual. [Aquí están las pruebas](https://github.com/Comunidad-OPR/herramientas/blob/HEAD/pruebas/test_cuentas.py), con archivos inventados de los que ya sabíamos la respuesta.

## Más formas de pedírsela

<details>
<summary><b>La cuenta de un solo producto</b></summary>

```
Usa pide-a-tiempo. En un buen día vendo 5 y mi proveedor tarda hasta 8 días. ¿Cuándo pido?
```
</details>

<details>
<summary><b>Una temporada</b></summary>

```
Usa pide-a-tiempo. El año pasado vendí 300 en Semana Santa, he crecido como 20 por ciento y tengo 60. ¿Cuánto pido?
```
</details>

<details>
<summary><b>La temporada pasada se te acabó</b></summary>

```
Usa pide-a-tiempo. Vendí 300, pero se me acabó a los 10 días de 15.
```
</details>

<details>
<summary><b>Lo que ya no se vende</b></summary>

```
Usa pide-a-tiempo y dime cuánto dinero tengo en mercancía que no se mueve.
```
</details>

<details>
<summary><b>Comprar para menos días</b></summary>

```
Usa pide-a-tiempo con estos archivos, pero nada más para 15 días.
```
</details>

## Qué no hace

- **No hace el pedido.** Si quieres, te escribe el mensaje y tú lo mandas.
- **No adivina lo que viene.** Se basa en tu historia. Una promoción o una temporada fuerte hay que decírsela.
- **No sabe lo que no vendiste por falta de producto.** Si se te acabó seguido, tus ventas se ven más bajas de lo que la gente quería.
- **No sabe qué es de temporada.** Lo navideño siempre se ve parado en julio. Díselo antes de rematar.
- **No resta tus ventas sola.** Hay que subir los archivos al día cada vez.

No la hemos probado en una cuenta gratis de Claude. Usa lo que Claude dice que viene en ese plan.

## Sigue con estas

- [Cuánto te deja](https://github.com/Comunidad-OPR/cuanto-te-deja), para comparar proveedores con flete y mínimo.
- [Antes de firmar](https://github.com/Comunidad-OPR/antes-de-firmar), para revisar la nota cuando llegue el pedido.
- [El plugin Números](https://github.com/Comunidad-OPR/numeros), con 4 skills y 2 agentes en una sola descarga.

¿Quieres que GitHub te avise cuando la mejoremos? Con tu cuenta, arriba a la derecha toca **Watch > Custom > Releases**. Y si te sirvió, déjale una **estrella**.

---

<p align="center">Hecho por <a href="https://oprsolutions.mx">OPR Solutions</a> para su comunidad · <a href="https://instagram.com/soyoswaldoopr">@soyoswaldoopr</a><br>Tecnología clara para crecer.</p>
