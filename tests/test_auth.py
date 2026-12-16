from conftest import ADMIN, crear_admin, enviar, iniciar_sesion


def test_sin_usuarios_redirige_a_configuracion_inicial(client):
    respuesta = client.get("/")
    assert respuesta.status_code == 302
    assert "/configuracion-inicial" in respuesta.headers["Location"]


def test_configuracion_inicial_crea_admin_y_se_bloquea(client, consultar):
    respuesta = crear_admin(client)
    assert respuesta.status_code == 302
    usuarios = consultar("SELECT usuario, rol, debe_cambiar_password FROM usuarios")
    assert [tuple(u) for u in usuarios] == [("admin", "admin", 0)]
    # Ya no se puede volver a usar
    assert client.get("/configuracion-inicial").status_code == 302
    assert consultar("SELECT accion FROM auditoria")[0][0] == "sistema.configuracion_inicial"


def test_configuracion_inicial_valida_password(client, consultar):
    enviar(client, "/configuracion-inicial",
           {"nombre": "X", "usuario": "x", "password": "corta", "confirmacion": "corta"})
    assert consultar("SELECT COUNT(*) FROM usuarios")[0][0] == 0


def test_login_correcto_e_incorrecto_quedan_auditados(client, consultar):
    crear_admin(client)
    malo = iniciar_sesion(client, password="equivocada")
    assert "incorrectos" in malo.get_data(as_text=True)
    bueno = iniciar_sesion(client)
    assert bueno.status_code == 302
    assert client.get("/").status_code == 200
    acciones = [r[0] for r in consultar("SELECT accion FROM auditoria ORDER BY id")]
    assert acciones == ["sistema.configuracion_inicial", "sesion.fallida", "sesion.inicio"]


def test_paginas_protegidas_piden_sesion(client):
    crear_admin(client)
    for ruta in ("/", "/usuarios/", "/auditoria/"):
        respuesta = client.get(ruta)
        assert respuesta.status_code == 302 and "/login" in respuesta.headers["Location"]


def test_logout(admin, consultar):
    respuesta = enviar(admin, "/logout", {}, ruta_formulario="/")
    assert respuesta.status_code == 302
    assert admin.get("/").status_code == 302
    assert consultar("SELECT accion FROM auditoria ORDER BY id DESC LIMIT 1")[0][0] == "sesion.cierre"


def test_post_sin_token_csrf_se_rechaza(client):
    crear_admin(client)
    respuesta = client.post("/login", data={"usuario": ADMIN["usuario"], "password": ADMIN["password"]})
    assert respuesta.status_code == 400


def test_no_redirige_a_otro_sitio(client):
    crear_admin(client)
    datos = {"usuario": ADMIN["usuario"], "password": ADMIN["password"]}
    respuesta = enviar(client, "/login?siguiente=//sitio-malo.com", datos, ruta_formulario="/login")
    assert respuesta.headers["Location"] == "/"


def test_cambiar_password_propia(admin, consultar):
    nueva = "otra-clave-segura"
    enviar(admin, "/mi-cuenta/contrasena",
           {"actual": ADMIN["password"], "nueva": nueva, "confirmacion": nueva})
    enviar(admin, "/logout", {}, ruta_formulario="/")
    assert iniciar_sesion(admin, password=nueva).status_code == 302


def test_cambiar_password_requiere_la_actual(admin):
    respuesta = enviar(admin, "/mi-cuenta/contrasena",
                       {"actual": "no-es", "nueva": "otra-clave-1", "confirmacion": "otra-clave-1"})
    assert "no es correcta" in respuesta.get_data(as_text=True)
