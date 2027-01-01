# GEiV
Proyecto Final de título IPLACEX - Bimestre V 2026
Plataforma web modular para la gestión de convenios, actividades y seguimiento administrativo de la Subunidad de Innovación y Vinculación de un hospital público de Chile.

# Tecnologías
**Frontend:** HTML5, Jinja2 y CSS3 propio responsive (sin Bootstrap).
<br>
**Backend:** Python 3.12 y Flask (Blueprints y servicios).
<br>
**Base de datos:** MySQL (`geiv_db`, normalización hasta 3FN).
<br>
**Despliegue:** Vercel (HTTPS).

# Estructura del repositorio
**frontend**: vistas y estilos responsive adaptados según cada rol de usuario.
<br>
**backend**: lógica de negocio, autenticación, permisos, alertas y auditoría.
<br>
**api**: integración de rutas y punto de entrada de la aplicación.
<br>
**database/geiv_db.sql**: script SQL que crea la base de datos `geiv_db`, las 8 tablas (`roles`, `usuarios`, `instituciones`, `convenios`, `actualizaciones_convenios`, `actividades`, `oficios_actividades` e `historial_cambios`), sus claves, índices y la carga inicial de roles.
<br>
**documentos**: documentación del proyecto, asociado a las figuras de los informes que incluye diagrama E-R de Chen, árbol funcional, prototipos, etc.

# Autor
Felipe Rosales-Lillo
Estudiante Analista Programador

# Fecha última actualización
01 de enero de 2027
