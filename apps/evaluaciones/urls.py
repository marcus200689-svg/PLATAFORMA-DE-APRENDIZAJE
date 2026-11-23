
from django.urls import path

from . import views
from . import profesor_views

app_name = "evaluaciones"

urlpatterns = [
    # Evaluaciones para estudiantes
    path(
        "",
        views.lista_evaluaciones,
        name="lista",
    ),

    path(
        "<int:evaluacion_id>/iniciar/",
        views.iniciar_evaluacion,
        name="iniciar",
    ),

    path(
        "intento/<int:intento_id>/",
        views.resolver_evaluacion,
        name="resolver",
    ),

    path(
        "intento/<int:intento_id>/enviar/",
        views.enviar_respuestas,
        name="enviar",
    ),

    path(
        "intento/<int:intento_id>/resultado/",
        views.resultado_evaluacion,
        name="resultado",
    ),

    # Inicio del panel docente: todas las evaluaciones
    path(
        "profesor/inicio/",
        profesor_views.profesor_inicio,
        name="profesor_inicio",
    ),

    # Mis evaluaciones: únicamente las propias
    path(
        "profesor/",
        profesor_views.profesor_lista_evaluaciones,
        name="profesor_lista",
    ),

    # Crear evaluación
    path(
        "profesor/crear/",
        profesor_views.profesor_crear_evaluacion,
        name="profesor_crear",
    ),

    # Editar evaluación
    path(
        "profesor/<int:evaluacion_id>/editar/",
        profesor_views.profesor_editar_evaluacion,
        name="profesor_editar",
    ),

    # Eliminar evaluación
    path(
        "profesor/<int:evaluacion_id>/eliminar/",
        profesor_views.profesor_eliminar_evaluacion,
        name="profesor_eliminar",
    ),

    # Administración de preguntas
    path(
        "profesor/<int:evaluacion_id>/preguntas/",
        profesor_views.profesor_lista_preguntas,
        name="profesor_preguntas",
    ),

    path(
        "profesor/<int:evaluacion_id>/preguntas/crear/",
        profesor_views.profesor_crear_pregunta,
        name="profesor_crear_pregunta",
    ),

    path(
        "profesor/<int:evaluacion_id>/preguntas/<int:pregunta_id>/editar/",
        profesor_views.profesor_editar_pregunta,
        name="profesor_editar_pregunta",
    ),

    # Alumnos participantes
    path(
        "profesor/alumnos/",
        profesor_views.profesor_lista_alumnos,
        name="profesor_alumnos",
    ),
    path(
        "profesor/usuarios/",
        profesor_views.profesor_usuarios,
        name="profesor_usuarios"),
    
    path(
        "profesor/alumnos/<int:alumno_id>/borrar-historial/",
        profesor_views.profesor_borrar_historial_alumno,
        name="profesor_borrar_historial_alumno"),
    
    path(
        "profesor/alumnos/<int:alumno_id>/eliminar/",
        profesor_views.profesor_eliminar_alumno,
        name="profesor_eliminar_alumno"),

    path(
        "profesor/alumnos/intento/<int:intento_id>/",
        profesor_views.profesor_detalle_intento,
        name="profesor_detalle_intento",
    ),
    path(
        "profesor/usuarios/<int:alumno_id>/eliminar/",
        profesor_views.profesor_eliminar_usuario_estudiante,
        name="profesor_eliminar_usuario_estudiante"
    ),
]
