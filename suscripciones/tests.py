"""
Pruebas de la API (JWT + Guardian + Webpay simulado).
Ejecutar: python manage.py test suscripciones
"""
from datetime import date, time
from unittest.mock import patch

from django.test import TestCase
from rest_framework.test import APIClient

from moduloPeliculas.models import Pelicula, Resena
from online.models import Usuario

from .models import Pago, Plan, Suscripcion

RESPUESTA_APROBADA = {
    'status': 'AUTHORIZED', 'response_code': 0, 'authorization_code': '1213',
    'payment_type_code': 'VN', 'card_detail': {'card_number': '6623'},
}


class ApiStreamingTests(TestCase):
    def setUp(self):
        self.ana = Usuario.objects.create_user('ana@demo.cl', 'ana', 'ClaveSegura123!')
        self.beto = Usuario.objects.create_user('beto@demo.cl', 'beto', 'ClaveSegura123!')
        self.pelicula = Pelicula.objects.create(
            nombre='Shrek de prueba', sucursal='PlazaOeste', genero='Comedia', clasificacion='TE',
            duracion=90, sala=1, fecha_exhibicion=date(2026, 12, 1), hora_exhibicion=time(18, 0),
            valor_ticket=4990,
        )
        self.plan = Plan.objects.get(nombre='Estándar')

    def cliente(self, usuario):
        c = APIClient()
        r = c.post('/api/token/', {'usuario': usuario.usuario, 'password': 'ClaveSegura123!'}, format='json')
        self.assertEqual(r.status_code, 200, r.content)
        c.credentials(HTTP_AUTHORIZATION='Bearer ' + r.data['access'])
        return c

    def pagar(self, cliente):
        with patch('suscripciones.webpay.crear_transaccion',
                   return_value={'token': 'tok-123', 'url': 'https://webpay3gint.transbank.cl/webpayserver/initTransaction'}):
            r = cliente.post('/api/suscripciones/', {'plan': self.plan.pk}, format='json')
        self.assertEqual(r.status_code, 201, r.content)
        return r

    def test_registro_y_token(self):
        r = APIClient().post('/api/registro/', {
            'usuario': 'nuevo', 'correo': 'nuevo@demo.cl', 'password': 'OtraClave2026!'}, format='json')
        self.assertEqual(r.status_code, 201, r.content)
        self.assertEqual(self.cliente(Usuario.objects.get(usuario='nuevo')).get('/api/perfil/').status_code, 200)

    def test_rutas_privadas_requieren_jwt(self):
        self.assertEqual(APIClient().get('/api/suscripciones/').status_code, 401)
        self.assertEqual(APIClient().get('/api/peliculas/').status_code, 200)

    def test_flujo_completo_de_pago(self):
        c = self.cliente(self.ana)
        self.assertEqual(c.get(f'/api/peliculas/{self.pelicula.pk}/ver/').status_code, 403)

        r = self.pagar(c)
        self.assertIn('checkout_url', r.data['webpay'])

        with patch('suscripciones.webpay.confirmar_transaccion', return_value=RESPUESTA_APROBADA) as commit:
            pagina = self.client.get('/pagos/webpay/retorno/', {'token_ws': 'tok-123'})
            self.client.get('/pagos/webpay/retorno/', {'token_ws': 'tok-123'})  # recarga
        self.assertEqual(pagina.status_code, 200)
        self.assertEqual(commit.call_count, 1)  # no se confirma dos veces

        self.assertEqual(Pago.objects.get().estado, 'aprobado')
        self.assertEqual(Suscripcion.objects.get().estado, 'activa')
        self.assertEqual(c.get(f'/api/peliculas/{self.pelicula.pk}/ver/').status_code, 200)

    def test_pago_anulado(self):
        self.pagar(self.cliente(self.ana))
        self.client.post('/pagos/webpay/retorno/', {'TBK_TOKEN': 'tok-123', 'TBK_ORDEN_COMPRA': 'x'})
        self.assertEqual(Pago.objects.get().estado, 'anulado')

    def test_guardian_aisla_suscripciones_entre_usuarios(self):
        self.pagar(self.cliente(self.ana))
        suscripcion = Suscripcion.objects.get()
        beto = self.cliente(self.beto)
        self.assertEqual(beto.get('/api/suscripciones/').data['count'], 0)
        self.assertEqual(beto.get('/api/pagos/').data['count'], 0)
        self.assertEqual(beto.post(f'/api/suscripciones/{suscripcion.pk}/cancelar/').status_code, 404)

    def test_guardian_solo_el_autor_edita_su_resena(self):
        ana = self.cliente(self.ana)
        r = ana.post('/api/resenas/', {'pelicula': self.pelicula.pk, 'puntuacion': 5, 'comentario': 'Genial'}, format='json')
        self.assertEqual(r.status_code, 201, r.content)
        url = f"/api/resenas/{r.data['id']}/"
        self.assertEqual(self.cliente(self.beto).patch(url, {'comentario': 'hackeado'}, format='json').status_code, 403)
        self.assertEqual(ana.patch(url, {'comentario': 'editado'}, format='json').status_code, 200)
        self.assertEqual(Resena.objects.get().comentario, 'editado')

    def test_solo_admin_crea_peliculas(self):
        r = self.cliente(self.ana).post('/api/peliculas/', {'nombre': 'X'}, format='json')
        self.assertEqual(r.status_code, 403)


class AccesoSoloSuscriptoresTests(TestCase):
    """El sitio funciona como Netflix: sin suscripción no se entra."""

    def setUp(self):
        self.cliente = Usuario.objects.create_user('c@demo.cl', 'cliente', 'ClaveSegura123!')
        self.tecnico = Usuario.objects.create_user('t@demo.cl', 'tecnico', 'ClaveSegura123!', tecnico=True)

    def test_visitante_ve_la_portada(self):
        self.assertContains(self.client.get('/'), 'Elige tu plan'.upper(), status_code=200)
        self.assertRedirects(self.client.get('/peliculas/'), '/', fetch_redirect_response=False)

    def test_cuenta_sin_suscripcion_va_a_planes(self):
        self.client.force_login(self.cliente)
        self.assertRedirects(self.client.get('/peliculas/'), '/planes/', fetch_redirect_response=False)
        self.assertRedirects(self.client.get('/'), '/planes/', fetch_redirect_response=False)

    def test_suscriptor_entra_al_sitio(self):
        s = Suscripcion.objects.create(usuario=self.cliente, plan=Plan.objects.first())
        s.activar()
        self.client.force_login(self.cliente)
        self.assertEqual(self.client.get('/peliculas/').status_code, 200)
        self.assertRedirects(self.client.get('/'), '/peliculas/', fetch_redirect_response=False)

    def test_equipo_entra_sin_suscripcion(self):
        self.client.force_login(self.tecnico)
        self.assertEqual(self.client.get('/peliculas/').status_code, 200)
