import re

from conftest import enviar, iniciar_sesion


def crear_usuario(cliente, usuario="oficina1", rol="oficina", password="inicial-123"):
    return enviar(cliente, "/usuarios/nuevo",
                  {"nombre": "Persona de Oficina", "usuario": usuario, "rol": rol,
                   "password": password, "confirmacion": password})


def id_de(consultar, usuario):
    return consultar("SELECT id FROM usuarios WHERE usuario = ?", (usuario,))[0][0]


def test_admin_crea_usuario_con_password_temporal(admin, consultar):
    assert crear_usuario(admin).status_code == 302
    fila = consultar("SELECT rol, debe_cambiar_password, activo FROM usuarios WHERE usuario='oficina1'")[0]
    assert tuple(fila) == ("oficina", 1, 1)
    registro = consultar("SELECT accion, detalle FROM auditoria ORDER BY id DESC LIMIT 1")[0]
    assert registro[0] == "usuario.crear" and "password" not in registro[1]


def test_usuario_repetido_no_se_crea(admin, consultar):
    crear_usuario(admin)
    respuesta = crear_usuario(admin, usuario="OFICINA1")  # sin distinguir mayúsculas
    assert "Ya existe" in respuesta.get_data(as_text=True)
    assert consultar("SELECT COUNT(*) FROM usuarios")[0][0] == 2


def test_nuevo_usuario_debe_cambiar_password_al_entrar(app, admin):
    crear_usuario(admin)
    otro = app.test_client()
    iniciar_sesion(otro, "oficina1", "inicial-123")
    respuesta = otro.get("/")
    assert respuesta.status_code == 302 and "/mi-cuenta/contrasena" in respuesta.headers["Location"]
    enviar(otro, "/mi-cuenta/contrasena",
           {"actual": "inicial-123", "nueva": "nueva-clave-9", "confirmacion": "nueva-clave-9"})
    assert otro.get("/").status_code == 200


def test_rol_oficina_no_entra_a_usuarios_ni_auditoria(app, admin):
    crear_usuario(admin)
    otro = app.test_client()
    iniciar_sesion(otro, "oficina1", "inicial-123")
    enviar(otro, "/mi-cuenta/contrasena",
           {"actual": "inicial-123", "nueva": "nueva-clave-9", "confirmacion": "nueva-clave-9"})
    assert otro.get("/usuarios/").status_code == 403
    assert otro.get("/auditoria/").status_code == 403


def test_editar_registra_solo_lo_que_cambio(admin, consultar):
    crear_usuario(admin)
    uid = id_de(consultar, "oficina1")
    enviar(admin, f"/usuarios/{uid}/editar",
           {"nombre": "Nombre Nuevo", "usuario": "oficina1", "rol": "oficina", "activo": "1"})
    detalle = consultar("SELECT detalle FROM auditoria WHERE accion='usuario.editar'")[0][0]
    assert "Nombre Nuevo" in detalle and "rol" not in detalle


def test_desactivar_impide_iniciar_sesion_y_cierra_su_sesion(app, admin, consultar):
    crear_usuario(admin)
    uid = id_de(consultar, "oficina1")
    otro = app.test_client()
    iniciar_sesion(otro, "oficina1", "inicial-123")
    enviar(admin, f"/usuarios/{uid}/editar",
           {"nombre": "Persona de Oficina", "usuario": "oficina1", "rol": "oficina"})  # sin «activo»
    assert consultar("SELECT activo FROM usuarios WHERE id=?", (uid,))[0][0] == 0
    assert "/login" in otro.get("/").headers["Location"]
    tercero = app.test_client()
    assert iniciar_sesion(tercero, "oficina1", "inicial-123").status_code == 200  # rechazado


def test_admin_no_puede_desactivarse_a_si_mismo(admin, consultar):
    uid = id_de(consultar, "admin")
    respuesta = enviar(admin, f"/usuarios/{uid}/editar",
                       {"nombre": "Encargado", "usuario": "admin", "rol": "admin"})
    assert "No puedes desactivarte" in respuesta.get_data(as_text=True)
    assert consultar("SELECT activo FROM usuarios WHERE id=?", (uid,))[0][0] == 1


def test_quitar_rol_a_otro_admin_es_posible_si_queda_uno(app, admin, consultar):
    crear_usuario(admin, usuario="admin2", rol="admin")
    uid2 = id_de(consultar, "admin2")
    # Quitar el rol a otro admin está bien porque queda el primero
    enviar(admin, f"/usuarios/{uid2}/editar",
           {"nombre": "Otro", "usuario": "admin2", "rol": "oficina", "activo": "1"})
    assert consultar("SELECT rol FROM usuarios WHERE id=?", (uid2,))[0][0] == "oficina"


def test_rol_invalido_se_rechaza(admin, consultar):
    respuesta = crear_usuario(admin, rol="superusuario")
    assert "rol válido" in respuesta.get_data(as_text=True)


def test_restablecer_password(app, admin, consultar):
    crear_usuario(admin)
    uid = id_de(consultar, "oficina1")
    respuesta = enviar(admin, f"/usuarios/{uid}/restablecer", {}, ruta_formulario="/usuarios/")
    temporal = re.search(r'user-select-all">(\w+)<', respuesta.get_data(as_text=True)).group(1)
    otro = app.test_client()
    assert iniciar_sesion(otro, "oficina1", temporal).status_code == 302
    assert "/mi-cuenta/contrasena" in otro.get("/").headers["Location"]


def test_auditoria_lista_y_filtra(admin):
    crear_usuario(admin)
    html = admin.get("/auditoria/?accion=usuario.crear").get_data(as_text=True)
    assert "Alta de usuario" in html and "oficina1" in html
    assert "Inicio de sesión</td>" not in html
