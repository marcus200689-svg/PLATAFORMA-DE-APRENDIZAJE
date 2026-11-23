
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied
from django.db import transaction
from django.db.models import Prefetch, Count
from django.db.models.deletion import ProtectedError
from django.shortcuts import render, redirect, get_object_or_404
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_POST
from apps.recomendaciones.models import Recomendacion
from django.db.models import Q
from django.core.paginator import Paginator
from apps.usuarios.models import Usuario
from apps.resultados.models import (
    ResultadoMateria,
    ResultadoTema,
    ResultadoHabilidad,
)

from .models import (
    Evaluacion,
    Pregunta,
    IntentoEvaluacion,
    RespuestaEstudiante,
)

from .forms import (
    EvaluacionForm,
    PreguntaForm,
    OpcionRespuestaFormSet,
)


def es_profesor_o_administrador(usuario):
    rol = getattr(usuario, "rol", "")

    return (
        rol == "docente"
        or rol == "administrador"
        or usuario.is_staff
        or usuario.is_superuser
    )


def es_docente(usuario):
    return (
        usuario.is_authenticated
        and getattr(usuario, "rol", "") == Usuario.Rol.DOCENTE
        and not usuario.is_staff
        and not usuario.is_superuser
    )


# ==========================================================
# INICIO DEL PANEL DOCENTE: TODAS LAS EVALUACIONES
# ==========================================================

@never_cache
@login_required
def profesor_inicio(request):
    if not es_profesor_o_administrador(request.user):
        raise PermissionDenied(
            "No tienes permiso para acceder al panel docente."
        )

    todas_evaluaciones = Evaluacion.objects.select_related(
        "creada_por",
    ).order_by("-fecha_creacion")

    contexto = {
        "todas_evaluaciones": todas_evaluaciones,
        "seccion_activa": "inicio",
    }

    return render(
        request,
        "profesores/inicio.html",
        contexto,
    )


# ==========================================================
# MIS EVALUACIONES: ÚNICAMENTE LAS DEL DOCENTE
# ==========================================================

@never_cache
@login_required
def profesor_lista_evaluaciones(request):
    if not es_profesor_o_administrador(request.user):
        raise PermissionDenied(
            "No tienes permiso para administrar evaluaciones."
        )

    evaluaciones = (
        Evaluacion.objects
        .select_related(
            "materia",
            "creada_por",
        )
        .annotate(
            total_intentos=Count("intentos")
        )
        .order_by("-fecha_creacion")
    )

    es_administrador = (
        request.user.is_staff
        or request.user.is_superuser
        or getattr(request.user, "rol", "") == "administrador"
    )

    if not es_administrador:
        evaluaciones = evaluaciones.filter(
            creada_por=request.user
        )

    contexto = {
        "evaluaciones": evaluaciones,
        "seccion_activa": "evaluaciones",
    }

    return render(
        request,
        "profesores/evaluaciones_lista.html",
        contexto,
    )


# ==========================================================
# CREAR EVALUACIÓN
# ==========================================================

@never_cache
@login_required
def profesor_crear_evaluacion(request):
    if not es_profesor_o_administrador(request.user):
        raise PermissionDenied(
            "No tienes permiso para crear evaluaciones."
        )

    if request.method == "POST":
        form = EvaluacionForm(request.POST)

        if form.is_valid():
            evaluacion = form.save(commit=False)
            evaluacion.creada_por = request.user
            evaluacion.save()

            messages.success(
                request,
                "La evaluación se creó correctamente."
            )

            return redirect("evaluaciones:profesor_lista")
    else:
        form = EvaluacionForm()

    return render(
        request,
        "profesores/evaluacion_formulario.html",
        {
            "form": form,
            "titulo_pagina": "Crear evaluación",
        },
    )


# ==========================================================
# EDITAR EVALUACIÓN
# ==========================================================

@never_cache
@login_required
def profesor_editar_evaluacion(request, evaluacion_id):
    if not es_profesor_o_administrador(request.user):
        raise PermissionDenied(
            "No tienes permiso para editar evaluaciones."
        )

    evaluacion = get_object_or_404(
        Evaluacion,
        pk=evaluacion_id,
    )

    es_administrador = (
        request.user.is_staff
        or request.user.is_superuser
        or getattr(request.user, "rol", "") == "administrador"
    )

    if (
        not es_administrador
        and evaluacion.creada_por_id != request.user.pk
    ):
        raise PermissionDenied(
            "Solo puedes editar las evaluaciones que creaste."
        )

    if request.method == "POST":
        form = EvaluacionForm(
            request.POST,
            instance=evaluacion,
        )

        if form.is_valid():
            form.save()

            messages.success(
                request,
                "La evaluación se actualizó correctamente."
            )

            return redirect("evaluaciones:profesor_lista")
    else:
        form = EvaluacionForm(instance=evaluacion)

    return render(
        request,
        "profesores/evaluacion_formulario.html",
        {
            "form": form,
            "titulo_pagina": "Editar evaluación",
        },
    )


# ==========================================================
# ELIMINAR EVALUACIÓN Y SUS REGISTROS RELACIONADOS
# ==========================================================

@never_cache
@login_required
@require_POST
def profesor_eliminar_evaluacion(request, evaluacion_id):
    if not es_profesor_o_administrador(request.user):
        raise PermissionDenied(
            "No tienes permiso para eliminar evaluaciones."
        )

    es_administrador = (
        request.user.is_staff
        or request.user.is_superuser
        or getattr(request.user, "rol", "") == "administrador"
    )

    evaluacion = get_object_or_404(
        Evaluacion,
        pk=evaluacion_id,
    )

    if (
        not es_administrador
        and evaluacion.creada_por_id != request.user.pk
    ):
        raise PermissionDenied(
            "Solo puedes eliminar las evaluaciones que creaste."
        )

    titulo_evaluacion = evaluacion.titulo

    try:
        with transaction.atomic():
            evaluacion.delete()

        messages.success(
            request,
            f"La evaluación '{titulo_evaluacion}' y sus registros "
            "relacionados se eliminaron correctamente."
        )

    except ProtectedError:
        messages.error(
            request,
            "No se pudo eliminar la evaluación porque todavía existen "
            "registros relacionados protegidos. Es necesario revisar "
            "las relaciones de los modelos."
        )

    return redirect("evaluaciones:profesor_lista")


# ==========================================================
# LISTA DE PREGUNTAS
# ==========================================================

@never_cache
@login_required
def profesor_lista_preguntas(request, evaluacion_id):
    if not es_profesor_o_administrador(request.user):
        raise PermissionDenied(
            "No tienes permiso para administrar preguntas."
        )

    es_administrador = (
        request.user.is_staff
        or request.user.is_superuser
        or getattr(request.user, "rol", "") == "administrador"
    )

    evaluacion = get_object_or_404(
        Evaluacion,
        pk=evaluacion_id,
    )

    if (
        not es_administrador
        and evaluacion.creada_por_id != request.user.pk
    ):
        raise PermissionDenied(
            "No puedes administrar preguntas de esta evaluación."
        )

    preguntas = evaluacion.preguntas.prefetch_related(
        "habilidades",
        "opciones",
    ).select_related("tema").order_by("orden", "id")

    return render(
        request,
        "profesores/preguntas_lista.html",
        {
            "evaluacion": evaluacion,
            "preguntas": preguntas,
        },
    )


# ==========================================================
# CREAR PREGUNTA
# ==========================================================

@never_cache
@login_required
def profesor_crear_pregunta(request, evaluacion_id):
    if not es_profesor_o_administrador(request.user):
        raise PermissionDenied(
            "No tienes permiso para crear preguntas."
        )

    es_administrador = (
        request.user.is_staff
        or request.user.is_superuser
        or getattr(request.user, "rol", "") == "administrador"
    )

    evaluacion = get_object_or_404(
        Evaluacion,
        pk=evaluacion_id,
    )

    if (
        not es_administrador
        and evaluacion.creada_por_id != request.user.pk
    ):
        raise PermissionDenied(
            "No puedes agregar preguntas a esta evaluación."
        )

    if request.method == "POST":
        form = PreguntaForm(request.POST)

        pregunta_temporal = Pregunta(evaluacion=evaluacion)

        formset = OpcionRespuestaFormSet(
            request.POST,
            instance=pregunta_temporal,
            prefix="opciones",
        )

        if form.is_valid() and formset.is_valid():
            with transaction.atomic():
                pregunta = form.save(commit=False)
                pregunta.evaluacion = evaluacion
                pregunta.save()
                form.save_m2m()

                formset.instance = pregunta
                formset.save()

            messages.success(
                request,
                "La pregunta y sus opciones se guardaron correctamente."
            )

            return redirect(
                "evaluaciones:profesor_preguntas",
                evaluacion_id=evaluacion.id,
            )

    else:
        form = PreguntaForm()

        pregunta_temporal = Pregunta(evaluacion=evaluacion)

        formset = OpcionRespuestaFormSet(
            instance=pregunta_temporal,
            prefix="opciones",
        )

    return render(
        request,
        "profesores/pregunta_formulario.html",
        {
            "form": form,
            "formset": formset,
            "evaluacion": evaluacion,
            "titulo_pagina": "Agregar pregunta",
        },
    )


# ==========================================================
# EDITAR PREGUNTA
# ==========================================================

@never_cache
@login_required
def profesor_editar_pregunta(request, evaluacion_id, pregunta_id):
    if not es_profesor_o_administrador(request.user):
        raise PermissionDenied(
            "No tienes permiso para editar preguntas."
        )

    es_administrador = (
        request.user.is_staff
        or request.user.is_superuser
        or getattr(request.user, "rol", "") == "administrador"
    )

    evaluacion = get_object_or_404(
        Evaluacion,
        pk=evaluacion_id,
    )

    if (
        not es_administrador
        and evaluacion.creada_por_id != request.user.pk
    ):
        raise PermissionDenied(
            "No puedes modificar esta evaluación."
        )

    pregunta = get_object_or_404(
        Pregunta,
        pk=pregunta_id,
        evaluacion=evaluacion,
    )

    if request.method == "POST":
        form = PreguntaForm(
            request.POST,
            instance=pregunta,
        )

        formset = OpcionRespuestaFormSet(
            request.POST,
            instance=pregunta,
            prefix="opciones",
        )

        if form.is_valid() and formset.is_valid():
            with transaction.atomic():
                form.save()
                formset.save()

            messages.success(
                request,
                "La pregunta se actualizó correctamente."
            )

            return redirect(
                "evaluaciones:profesor_preguntas",
                evaluacion_id=evaluacion.id,
            )

    else:
        form = PreguntaForm(instance=pregunta)

        formset = OpcionRespuestaFormSet(
            instance=pregunta,
            prefix="opciones",
        )

    return render(
        request,
        "profesores/pregunta_formulario.html",
        {
            "form": form,
            "formset": formset,
            "evaluacion": evaluacion,
            "titulo_pagina": "Editar pregunta",
        },
    )


# ==========================================================
# ALUMNOS QUE REALIZARON EVALUACIONES
# ==========================================================

@never_cache
@login_required
def profesor_lista_alumnos(request):

    if not es_docente(request.user):
        raise PermissionDenied(
            "Esta sección está disponible únicamente para docentes."
        )

    intentos_docente = (
        IntentoEvaluacion.objects.filter(
            evaluacion__creada_por=request.user,
            estudiante__rol=Usuario.Rol.ESTUDIANTE,
        )
        .select_related(
            "evaluacion",
            "evaluacion__materia",
        )
        .order_by("-fecha_inicio")
    )

    alumnos = (
        Usuario.objects.filter(
            rol=Usuario.Rol.ESTUDIANTE,
            intentos_evaluacion__evaluacion__creada_por=request.user,
        )
        .distinct()
        .order_by("first_name", "last_name", "username")
        .prefetch_related(
            Prefetch(
                "intentos_evaluacion",
                queryset=intentos_docente,
                to_attr="intentos_docente",
            )
        )
    )

    total_alumnos = alumnos.count()
    total_intentos = intentos_docente.count()
    intentos_finalizados = intentos_docente.filter(
        finalizado=True
    ).count()
    intentos_en_proceso = intentos_docente.filter(
        finalizado=False
    ).count()

    contexto = {
        "alumnos": alumnos,
        "total_alumnos": total_alumnos,
        "total_intentos": total_intentos,
        "intentos_finalizados": intentos_finalizados,
        "intentos_en_proceso": intentos_en_proceso,
        "seccion_activa": "alumnos",
    }

    return render(
        request,
        "profesores/alumnos_evaluaciones.html",
        contexto,
    )


# ==========================================================
# DETALLE DE UN INTENTO DE EVALUACIÓN
# ==========================================================


# ==========================================================
# DETALLE DE UN INTENTO DE EVALUACIÓN
# ==========================================================

@never_cache
@login_required
def profesor_detalle_intento(request, intento_id):

    if not es_docente(request.user):
        raise PermissionDenied(
            "Esta sección está disponible únicamente para docentes."
        )

    # Obtener únicamente el intento de una evaluación
    # creada por el docente que inició sesión.
    intento = get_object_or_404(
        IntentoEvaluacion.objects.select_related(
            "estudiante",
            "evaluacion",
            "evaluacion__materia",
        ),
        pk=intento_id,
        evaluacion__creada_por=request.user,
        estudiante__rol=Usuario.Rol.ESTUDIANTE,
    )

    # Respuestas correspondientes exclusivamente a este intento.
    respuestas = (
        RespuestaEstudiante.objects.filter(
            intento=intento,
            pregunta__evaluacion=intento.evaluacion,
        )
        .select_related(
            "pregunta",
            "pregunta__tema",
            "opcion_seleccionada",
        )
        .prefetch_related(
            "pregunta__opciones",
            "pregunta__habilidades",
        )
        .order_by(
            "pregunta__orden",
            "pregunta__id",
        )
    )

    # Resultado por materia del intento actual.
    resultado_materia = (
        ResultadoMateria.objects.filter(
            intento=intento,
        )
        .select_related("materia")
        .first()
    )

    # Resultados por tema del intento actual.
    resultados_temas = (
        ResultadoTema.objects.filter(
            intento=intento,
        )
        .select_related(
            "tema",
            "tema__materia",
        )
        .order_by("tema__nombre")
    )

    # Resultados por habilidad del intento actual.
    resultados_habilidades = (
        ResultadoHabilidad.objects.filter(
            intento=intento,
        )
        .select_related("habilidad")
        .order_by("habilidad__nombre")
    )

    # Recomendaciones del estudiante y del intento actual.
    recomendaciones = (
        Recomendacion.objects.filter(
            intento=intento,
            estudiante=intento.estudiante,
        )
        .select_related(
            "tema",
            "habilidad",
        )
        .order_by("-fecha_creacion", "prioridad")
    )

    contexto = {
        "intento": intento,
        "respuestas": respuestas,
        "resultado_materia": resultado_materia,
        "resultados_temas": resultados_temas,
        "resultados_habilidades": resultados_habilidades,
        "recomendaciones": recomendaciones,
        "seccion_activa": "alumnos",
    }

    return render(
        request,
        "profesores/alumno_intento_detalle.html",
        contexto,
    )


# ==========================================================
# ACCIONES ADMINISTRATIVAS DE ALUMNOS PARTICIPANTES
# ==========================================================

@never_cache
@login_required
@require_POST
def profesor_borrar_historial_alumno(request, alumno_id):

    if not es_docente(request.user):
        raise PermissionDenied(
            "Esta acción está disponible únicamente para docentes."
        )

    # El alumno debe tener participación en al menos una
    # evaluación creada por el docente actual.
    
    alumno = get_object_or_404(
        Usuario.objects.filter(
            pk=alumno_id,
            rol=Usuario.Rol.ESTUDIANTE,
            intentos_evaluacion__evaluacion__creada_por=request.user,
        ).distinct()
    )

    # Solo se eliminan los intentos de las evaluaciones
    # pertenecientes al docente que inició sesión.
    intentos = IntentoEvaluacion.objects.filter(
        estudiante=alumno,
        evaluacion__creada_por=request.user,
    )

    with transaction.atomic():
        total_eliminados = intentos.count()

        if total_eliminados:
            intentos.delete()

    messages.success(
        request,
        (
            f"Se borró correctamente el historial de "
            f"{alumno.username}. Se eliminaron "
            f"{total_eliminados} intento(s)."
        )
    )

    return redirect("evaluaciones:profesor_alumnos")


@never_cache
@login_required
@require_POST
def profesor_eliminar_alumno(request, alumno_id):

    if not es_docente(request.user):
        raise PermissionDenied(
            "Esta acción está disponible únicamente para docentes."
        )

    # El alumno debe pertenecer al ámbito de participación
    # del docente actual.
    
    alumno = get_object_or_404(
        Usuario.objects.filter(
            pk=alumno_id,
            rol=Usuario.Rol.ESTUDIANTE,
            intentos_evaluacion__evaluacion__creada_por=request.user,
        ).distinct()
    )

    # Revisar todos los intentos del alumno, no solamente
    # los del docente actual.
    intentos_ajenos = IntentoEvaluacion.objects.filter(
        estudiante=alumno,
    ).exclude(
        evaluacion__creada_por=request.user,
    )

    if intentos_ajenos.exists():
        messages.error(
            request,
            (
                "No se puede eliminar esta cuenta porque el alumno "
                "también tiene intentos registrados en evaluaciones "
                "de otros docentes. No se modificó ningún registro."
            )
        )
        return redirect("evaluaciones:profesor_alumnos")
    
    confirmacion = request.POST.get("confirmacion_usuario", "").strip()
    if confirmacion != alumno.username:
        messages.error(
            request,
            "La confirmación no coincide. No se eliminó la cuenta.")
        return redirect("evaluaciones:profesor_alumnos")

    nombre_alumno = alumno.username

    try:
        with transaction.atomic():

            # Bloquear los intentos del alumno durante la operación.
            intentos = IntentoEvaluacion.objects.filter(
                estudiante=alumno,
            )

            # Los intentos eliminan en cascada sus respuestas,
            # resultados y recomendaciones relacionadas.
            intentos.delete()

            # Eliminar la cuenta del alumno.
            alumno.delete()

    except ProtectedError:
        messages.error(
            request,
            (
                "No se pudo eliminar la cuenta porque existen "
                "otros registros protegidos relacionados con el alumno. "
                "No se completó la eliminación."
            )
        )
        return redirect("evaluaciones:profesor_alumnos")

    messages.success(
        request,
        f"La cuenta del alumno {nombre_alumno} se eliminó correctamente."
    )

    return redirect("evaluaciones:profesor_alumnos")



# ==========================================================
# SECCIÓN DE USUARIOS REGISTRADOS
# ==========================================================

@never_cache
@login_required
def profesor_usuarios(request):

    # Verificar que el usuario autenticado sea docente.
    if not es_docente(request.user):
        raise PermissionDenied(
            "Esta sección está disponible únicamente para docentes."
        )

    # Consultar exclusivamente usuarios con rol de estudiante.
    estudiantes = Usuario.objects.filter(
        rol=Usuario.Rol.ESTUDIANTE
    )

    # Búsqueda por nombre, apellidos, correo o nombre de usuario.
    busqueda = request.GET.get("buscar", "").strip()

    if busqueda:
        estudiantes = estudiantes.filter(
            Q(username__icontains=busqueda)
            | Q(first_name__icontains=busqueda)
            | Q(last_name__icontains=busqueda)
            | Q(email__icontains=busqueda)
        )

    # Ordenamiento mediante opciones permitidas.
    orden = request.GET.get("orden", "recientes")

    opciones_orden = {
        "recientes": "-date_joined",
        "antiguos": "date_joined",
        "nombre_asc": "first_name",
        "nombre_desc": "-first_name",
        "usuario": "username",
        "correo": "email",
    }

    campo_orden = opciones_orden.get(orden, "-date_joined")

    estudiantes = estudiantes.order_by(
        campo_orden,
        "username"
    )

    # Contador total de estudiantes registrados.
    total_estudiantes = Usuario.objects.filter(
        rol=Usuario.Rol.ESTUDIANTE
    ).count()

    # Paginación: 10 estudiantes por página.
    paginador = Paginator(estudiantes, 10)

    numero_pagina = request.GET.get("pagina", 1)
    pagina_obj = paginador.get_page(numero_pagina)

    contexto = {
        "estudiantes": pagina_obj,
        "pagina_obj": pagina_obj,
        "total_estudiantes": total_estudiantes,
        "total_resultados": paginador.count,
        "busqueda": busqueda,
        "orden": orden,
        "seccion_activa": "usuarios",
    }

    return render(
        request,
        "profesores/usuarios.html",
        contexto
    )

# ==========================================================
# ELIMINAR ESTUDIANTES DESDE LA SECCIÓN USUARIOS
# ==========================================================

@never_cache
@login_required
@require_POST
def profesor_eliminar_usuario_estudiante(request, alumno_id):

    # Verificar que la acción la realice un docente.
    if not es_docente(request.user):
        raise PermissionDenied(
            "Esta acción está disponible únicamente para docentes."
        )

    # Buscar exclusivamente una cuenta con rol de estudiante.
    alumno = get_object_or_404(
        Usuario,
        pk=alumno_id,
        rol=Usuario.Rol.ESTUDIANTE,
    )

    # Confirmación obligatoria del nombre de usuario.
    confirmacion = request.POST.get(
        "confirmacion_usuario", ""
    ).strip()

    if confirmacion != alumno.username:
        messages.error(
            request,
            "La confirmación no coincide. No se eliminó la cuenta."
        )
        return redirect("evaluaciones:profesor_usuarios")

    # No borrar intentos que pertenezcan a evaluaciones de otros docentes.
    intentos_ajenos = IntentoEvaluacion.objects.filter(
        estudiante=alumno,
    ).exclude(
        evaluacion__creada_por=request.user,
    )

    if intentos_ajenos.exists():
        messages.error(
            request,
            "No se puede eliminar esta cuenta porque tiene intentos "
            "en evaluaciones de otros docentes. No se modificó ningún registro."
        )
        return redirect("evaluaciones:profesor_usuarios")

    nombre_alumno = alumno.username

    try:
        with transaction.atomic():
            # Eliminar primero los intentos propios y sus resultados relacionados.
            IntentoEvaluacion.objects.filter(
                estudiante=alumno,
                evaluacion__creada_por=request.user,
            ).delete()

            # Eliminar la cuenta del estudiante.
            alumno.delete()

    except ProtectedError:
        messages.error(
            request,
            "No se pudo eliminar la cuenta porque existen otros registros "
            "protegidos relacionados con el estudiante."
        )
        return redirect("evaluaciones:profesor_usuarios")

    messages.success(
        request,
        f"La cuenta del estudiante {nombre_alumno} se eliminó correctamente."
    )

    return redirect("evaluaciones:profesor_usuarios")
