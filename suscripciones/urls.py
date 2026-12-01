from django.urls import path

from . import views

app_name = 'suscripciones'

urlpatterns = [
    path('planes/', views.planes, name='planes'),
    path('planes/<int:plan_id>/pagar/', views.pagar, name='pagar'),
    path('suscripcion/<int:pk>/cancelar/', views.cancelar, name='cancelar'),
    path('pagos/webpay/ir/<str:token>/', views.ir_a_webpay, name='webpay_ir'),
    path('pagos/webpay/estado/<str:token>/', views.pago_estado, name='webpay_estado'),
    path('pagos/webpay/resultado/<str:token>/', views.resultado_pago, name='webpay_resultado'),
    path('pagos/webpay/retorno/', views.webpay_retorno, name='webpay_retorno'),
]
