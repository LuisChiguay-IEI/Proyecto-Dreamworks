from django.contrib import admin
from django.urls import path, include, re_path
from django.conf import settings
from django.views.static import serve
from django.views.generic import RedirectView
from rest_framework.routers import DefaultRouter
from rest_framework_simplejwt.views import TokenObtainPairView, TokenRefreshView, TokenVerifyView
from moduloPeliculas.api_views import PeliculaViewSet, ResenaViewSet
from suscripciones.views import portada
from suscripciones.api_views import PlanViewSet, SuscripcionViewSet, PagoViewSet
from online.api_views import RegistroView, PerfilView
from online.views import GestionarCaso, CerrarCaso, ValorarSolucion, Index, Inicio, RegisterView, LoginView, ViewRespuestas, logout_view, AgregarNotaInterna, MarcarSolucion
from administracion.views import NotasInternas, IndexAdmin, BorrarPregunta, GestionUsuarios, EliminarUsuario, ModificarPregunta, AnalyticsIA

# Configuración de rutas para la API REST
router = DefaultRouter()
router.register(r'peliculas', PeliculaViewSet)
router.register(r'resenas', ResenaViewSet, basename='resena')
router.register(r'planes', PlanViewSet, basename='plan')
router.register(r'suscripciones', SuscripcionViewSet, basename='suscripcion')
router.register(r'pagos', PagoViewSet, basename='pago')

urlpatterns = [
    path('peliculas/', include('moduloPeliculas.urls')),
    path('Consulta/<int:idPregunta>/gestion/', GestionarCaso, name='gestionar_caso'),
    path('Consulta/<int:idPregunta>/cerrar/', CerrarCaso, name='cerrar_caso'),
    path('Consulta/<int:idPregunta>/solucion/<int:idRespuesta>/valorar/', ValorarSolucion, name='valorar_solucion'),
    path('NotasInternas/', NotasInternas, name='notas_internas'),
    path('Consulta/<int:idPregunta>/nota/', AgregarNotaInterna, name='agregar_nota_interna'),
    path('Consulta/<int:idPregunta>/solucion/<int:idRespuesta>/', MarcarSolucion, name='marcar_solucion'),
    # El modo invitado se eliminó: ahora se entra con una cuenta suscrita.
    path('Invitado/', RedirectView.as_view(pattern_name='portada'), name='invitado'),
    path('admin/', admin.site.urls),
    # Portada tipo Netflix: iniciar sesión o suscribirse
    path('', portada, name='portada'),
    path('bienvenida/', Index, name='index'),
    path('Administracion/', IndexAdmin, name='administracion'),
    path('AnalyticsIA/', AnalyticsIA, name='analytics_ia'),
    path('Login/', LoginView.as_view(), name='Login'),
    path('Register/', RegisterView.as_view(), name='Register'),
    path('Inicio/<int:id>/', Inicio, name='inicio'),

    # Usar vista personalizada para logout
    path('Logout/', logout_view, name='Logout'),

    path('Respuesta/<int:idUser>/<int:idPregunta>/', ViewRespuestas, name='respuestas'),
    path('BorrarPregunta/<int:idUser>/<int:idPregunta>/', BorrarPregunta, name='borrar_pregunta'),
    path('GestionUsuarios/', GestionUsuarios, name='gestion_usuarios'),
    path('EliminarUsuario/<int:idUser>/', EliminarUsuario, name='eliminar_usuario'),
    path('ModificarPregunta/<int:idPregunta>/', ModificarPregunta, name='modificar_pregunta'),

    # Suscripciones (páginas web) y retorno de Webpay
    path('', include('suscripciones.urls')),

    # Autenticación JWT (Simple JWT)
    path('api/token/', TokenObtainPairView.as_view(), name='token_obtain_pair'),
    path('api/token/refresh/', TokenRefreshView.as_view(), name='token_refresh'),
    path('api/token/verify/', TokenVerifyView.as_view(), name='token_verify'),
    path('api/registro/', RegistroView.as_view(), name='api_registro'),
    path('api/perfil/', PerfilView.as_view(), name='api_perfil'),

    # Rutas de la API REST (peliculas, resenas, planes, suscripciones, pagos)
    path('api/', include(router.urls)),

    # Ruta explícita para servir imágenes de media/ en Render (producción)
    re_path(r'^media/(?P<path>.*)$', serve, {'document_root': settings.MEDIA_ROOT}),
]
