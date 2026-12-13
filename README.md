# Barra lateral desplegable para Krita

- Este complemento fue creado en base a Buli Notes de xanathon, pero replanteado a mi manera con funciones nuevas.
https://codeberg.org/xanathon/DoctorDocker 
Barras laterales de iconos **tipo Photoshop** para **Krita**. Reúne tus paneles (capas, color, pinceles, historial…) en una barra compacta y ábrelos como paneles flotantes solo cuando los necesites, para dejar más espacio al lienzo.

Funciona con **PyQt5 y PyQt6**, sin dependencias externas.

<!-- Añade tus capturas, por ejemplo en una carpeta /imagenes -->
## Barra compacta
<img width="258" height="755" alt="image" src="https://github.com/user-attachments/assets/165d0c76-2aec-4833-9d6d-10c59b2688db" />

## Barra expandida
<img width="379" height="763" alt="image" src="https://github.com/user-attachments/assets/5a242b9f-9963-4761-a340-663404d1f82a" />

## Configuracion
<img width="660" height="760" alt="image" src="https://github.com/user-attachments/assets/78250e1e-36e6-4401-b194-ad1a14b7b3bc" />


## Características

- **Barra de botones** que sustituye a los paneles anclados: un clic abre el panel, otro lo cierra.
- **Modo compacto** (solo iconos) o **expandido** (icono + nombre).
- **Hasta 4 barras independientes**, cada una con sus propios paneles y opciones. Se activan en *Ventana → Dockers → DoctorDocker*, *DoctorDocker 1*, *2* y *3*.
- **Reordenar arrastrando**: arrastra un botón a otra posición de la barra.
- **Agrupar paneles**: suelta un botón sobre otro para unirlos. El panel abierto muestra **pestañas** con todos los miembros del grupo.
- **Separadores** para organizar la barra visualmente.
- **Iconos con emoji** personalizables. Al añadir un panel se propone uno automáticamente según su nombre (capas 🗂, color 🎨, pinceles 🖌, historial 🕘…).
- **Configuración guardada** en Krita, por barra.
- Un mismo panel no puede estar en dos barras a la vez, para evitar conflictos con las pestañas.

## Opciones

Cada barra tiene su propia configuración:

| Opción | Descripción |
|--------|-------------|
| Barra expandida | Muestra icono + nombre en lugar de solo el icono |
| Abrir un solo panel a la vez | Al abrir un panel se cierra el anterior |
| Cerrar al hacer clic en el lienzo | Los paneles abiertos se ocultan al pintar o pulsar el lienzo |
| Ocultar los paneles al iniciar Krita | Oculta los paneles que están en la barra al arrancar |
| Apilar hacia abajo | Los paneles abiertos se apilan en vertical en lugar de ir en fila |

## Requisitos

- [Krita](https://krita.org/) con soporte de scripts de Python (incluido en las versiones oficiales).

## Instalación

1. Descarga este repositorio (**Code → Download ZIP**) o clónalo.
2. En Krita abre **Configuración → Administrar recursos → Abrir carpeta de recursos**.
3. Entra en la carpeta `pykrita` (créala si no existe).
4. Copia dentro de `pykrita`:
   - %APPDATA%\krita\pykrita
   - la carpeta `doctor_docker/` <!-- ajusta si tu carpeta se llama distinto -->
   - el archivo `doctor_docker.desktop`

   Debe quedar así:

   ```
   pykrita/
   ├── doctor_docker.desktop
   └── doctor_docker/
       ├── __init__.py
       ├── common.py
       ├── doctor_docker.py
       └── widgets.py
   ```
5. Reinicia Krita.
6. Ve a **Configuración → Configurar Krita → Administrador de scripts de Python** y activa **DoctorDocker**.
7. Reinicia Krita otra vez.
8. Activa la barra en **Configuración → Paneles** (o **Ventana → Dockers**) → **DoctorDocker**.

## Uso rápido

1. Abre el panel **DoctorDocker** y accede a su **configuración**. <!-- indica aquí el botón o menú exacto que abre el diálogo -->
2. En **Añadir panel**, elige un panel de Krita y pulsa **＋ Añadir**. Repite con los que quieras.
3. Cambia el **icono** (emoji) de cada botón, reordénalos con ▲ ▼ o inserta **separadores**.
4. Marca las opciones que prefieras y acepta.
5. Haz clic en un botón de la barra para abrir o cerrar su panel.
6. Para agrupar paneles, **arrastra un botón sobre otro**; para reordenar, arrástralo entre dos botones. Un recuadro o una línea indican dónde caerá.

## Estructura del proyecto

```
doctor_docker/
├── __init__.py        # Registra las barras (hasta MAX_BARS) como dockers de Krita
├── common.py          # Compatibilidad PyQt5/6, ajustes guardados y utilidades
├── doctor_docker.py   # Lógica principal de la barra y los paneles flotantes
└── widgets.py         # Botones arrastrables, contenedor, pestañas de grupo y diálogo de configuración
```

Para cambiar el número de barras disponibles, edita `MAX_BARS` en `common.py`.

## Problemas conocidos / notas

- Si no aparece, comprueba que está activado en el *Administrador de scripts de Python* y que `doctor_docker.desktop` está junto a la carpeta, no dentro.
- Si un panel no aparece en la lista de «Añadir panel», puede que ya esté en otra barra DoctorDocker.
- Si falla al arrancar, revisa el registro de depuración de Krita (**Ayuda → Mostrar registro de depuración**).

## Contribuir

Las sugerencias y los *pull requests* son bienvenidos. Abre un *issue* para reportar errores o proponer mejoras.

## Licencia

<!-- Elige una licencia (MIT, GPL-3.0...) y añade el archivo LICENSE -->
Pendiente de definir.

## Autor

Creado por ** [@Orquoest](https://github.com/Orquoest1233)**.
