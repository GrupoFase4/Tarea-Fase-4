import logging
from abc import ABC, abstractmethod

# =====================================================================
# 1. CONFIGURACIÓN DE LOGS Y EXCEPCIONES PERSONALIZADAS
# =====================================================================
logging.basicConfig(
    filename="software_fj_errors.log",
    level=logging.INFO,
    format="%(asctime)s - %(levelname)s - [%(filename)s:%(lineno)d] - %(message)s",
    encoding="utf-8"
)

class SoftwareFJException(Exception):
    """Clase base para todas las excepciones del sistema."""
    def __init__(self, mensaje):
        super().__init__(mensaje)
        logging.error(mensaje)  # Registro automático en el archivo de logs cuando se genera

class ClienteInvalidoError(SoftwareFJException):
    """Se lanza cuando los datos del cliente no cumplen con las validaciones."""
    pass

class ServicioNoDisponibleError(SoftwareFJException):
    """Se lanza cuando un servicio no está disponible o tiene parámetros inconsistentes."""
    pass

class ReservaInvalidaError(SoftwareFJException):
    """Se lanza ante operaciones no permitidas en las reservas (ej. doble cancelación)."""
    pass


# =====================================================================
# 2. MODELO DE DOMINIO (ABSTRACCIÓN, HERENCIA Y ENCAPSULACIÓN)
# =====================================================================

class EntidadSistema(ABC):
    """Clase abstracta que representa entidades generales del sistema."""
    def __init__(self, id_entidad: str):
        self._id_entidad = id_entidad

    @property
    def id_entidad(self):
        return self._id_entidad

    @abstractmethod
    def obtener_detalles(self) -> str:
        pass


class Cliente(EntidadSistema):
    """Clase Cliente con validaciones robustas y encapsulación."""
    def __init__(self, id_cliente: str, nombre: str, email: str):
        super().__init__(id_cliente)
        self.nombre = nombre
        self.email = email  

    @property
    def nombre(self):
        return self._nombre

    @nombre.setter
    def nombre(self, valor: str):
        if not valor or len(valor.strip()) < 3:
            raise ClienteInvalidoError(f"Nombre inválido: '{valor}'. Debe tener al menos 3 caracteres.")
        self._nombre = valor.strip()

    @property
    def email(self):
        return self._email

    @email.setter
    def email(self, valor: str):
        if "@" not in valor or "." not in valor:
            raise ClienteInvalidoError(f"Email inválido: '{valor}'. Debe contener '@' y '.'")
        self._email = valor

    def obtener_detalles(self) -> str:
        return f"Cliente ID: {self.id_entidad} | Nombre: {self.nombre} | Email: {self.email}"


# =====================================================================
# 3. JERARQUÍA DE SERVICIOS (POLIMORFISMO Y SOBRECARGA SIMULADA)
# =====================================================================

class Servicio(EntidadSistema, ABC):
    """Clase abstracta base para los servicios de Software FJ."""
    def __init__(self, id_servicio: str, nombre_servicio: str, costo_base: float):
        super().__init__(id_servicio)
        self.nombre_servicio = nombre_servicio
        if costo_base < 0:
            raise ServicioNoDisponibleError("El costo base no puede ser negativo.")
        self.costo_base = costo_base

    @abstractmethod
    def calcular_costo(self, horas_o_dias: int) -> float:
        pass

    def calcular_costo_avanzado(self, duracion: int, descuento: float = 0.0, impuesto: float = 0.19) -> float:
        """Método sobrecargado mediante parámetros opcionales y valores por defecto."""
        costo = self.calcular_costo(duracion)
        costo_con_descuento = costo * (1 - descuento)
        return costo_con_descuento * (1 + impuesto)


class ReservaSala(Servicio):
    """Servicio Especializado 1: Reserva de Salas."""
    def __init__(self, id_servicio: str, capacidad: int, costo_hora: float):
        super().__init__(id_servicio, "Reserva de Sala", costo_hora)
        if capacidad <= 0:
            raise ServicioNoDisponibleError("La capacidad de la sala debe ser mayor a 0.")
        self.capacidad = capacidad

    def calcular_costo(self, horas: int) -> float:
        if horas <= 0: 
            raise ServicioNoDisponibleError("Las horas de uso de la sala deben ser mayores a cero.")
        factor = 1.2 if self.capacidad > 20 else 1.0
        return self.costo_base * horas * factor

    def obtener_detalles(self) -> str:
        return f"Sala [{self.id_entidad}] - Capacidad: {self.capacidad} pers. - Costo/Hora: ${self.costo_base}"


class AlquilerEquipo(Servicio):
    """Servicio Especializado 2: Alquiler de Equipos."""
    def __init__(self, id_servicio: str, tipo_equipo: str, costo_dia: float, stock: int):
        super().__init__(id_servicio, f"Alquiler de {tipo_equipo}", costo_dia)
        self.tipo_equipo = tipo_equipo
        self.stock = stock

    def calcular_costo(self, dias: int) -> float:
        if dias <= 0: 
            raise ServicioNoDisponibleError("Los días de alquiler deben ser mayores a cero.")
        if self.stock <= 0: 
            raise ServicioNoDisponibleError(f"No hay stock disponible para el equipo {self.tipo_equipo}.")
        descuento = 0.9 if dias > 5 else 1.0
        return self.costo_base * dias * descuento

    def obtener_detalles(self) -> str:
        return f"Equipo [{self.id_entidad}] - {self.tipo_equipo} - Stock: {self.stock} - Costo/Día: ${self.costo_base}"


class AsesoriaEspecializada(Servicio):
    """Servicio Especializado 3: Asesorías."""
    def __init__(self, id_servicio: str, area: str, costo_hora: float, mentor_disponible: bool = True):
        super().__init__(id_servicio, f"Asesoría en {area}", costo_hora)
        self.area = area
        self.mentor_disponible = mentor_disponible

    def calcular_costo(self, horas: int) -> float:
        if horas <= 0: 
            raise ServicioNoDisponibleError("Las horas de asesoría deben ser mayores a cero.")
        if not self.mentor_disponible:
            raise ServicioNoDisponibleError(f"El consultor para el área {self.area} no está disponible.")
        return self.costo_base * horas

    def obtener_detalles(self) -> str:
        dispo = "Sí" if self.mentor_disponible else "No"
        return f"Asesoría [{self.id_entidad}] - Área: {self.area} - Disponible: {dispo} - Costo/Hora: ${self.costo_base}"


# =====================================================================
# 4. GESTIÓN DE RESERVAS Y MANEJO DE EXCEPCIONES AVANZADO
# =====================================================================

class Reserva(EntidadSistema):
    """Clase Reserva que integra Cliente y Servicio con bloques try-except-else-finally."""
    def __init__(self, id_reserva: str, cliente: Cliente, servicio: Servicio, duracion: int):
        super().__init__(id_reserva)
        if not isinstance(cliente, Cliente):
            raise ReservaInvalidaError("Se requiere un objeto Cliente válido.")
        if not isinstance(servicio, Servicio):
            raise ReservaInvalidaError("Se requiere un objeto Servicio válido.")
        
        self.cliente = cliente
        self.servicio = servicio
        self.duracion = duracion
        self._estado = "PENDIENTE"
        self._costo_total = 0.0

    @property
    def estado(self):
        return self._estado

    @property
    def costo_total(self):
        return self._costo_total

    def confirmar_reserva(self, desc: float = 0.0):
        if self._estado != "PENDIENTE":
            raise ReservaInvalidaError(f"No se puede confirmar una reserva en estado {self._estado}.")
        
        # Uso estricto de try / except / else / finally con encadenamiento de excepciones (raise ... from)
        try:
            self._costo_total = self.servicio.calcular_costo_avanzado(self.duracion, descuento=desc)
        except ServicioNoDisponibleError as e:
            raise ReservaInvalidaError("Error al procesar el costo del servicio para la reserva.") from e
        except Exception as e:
            raise ReservaInvalidaError("Error crítico inesperado en el cálculo de la reserva.") from e
        else:
            self._estado = "CONFIRMADA"
            logging.info(f"Reserva {self.id_entidad} confirmada exitosamente.")
        finally:
            logging.info(f"Auditoría: Intento de confirmación procesado para Reserva ID: {self.id_entidad}.")

    def cancelar_reserva(self):
        if self._estado == "CANCELADA":
            raise ReservaInvalidaError("Operación denegada: La reserva ya se encuentra cancelada.")
        self._estado = "CANCELADA"
        logging.info(f"Reserva {self.id_entidad} ha sido marcada como CANCELADA.")

    def obtener_detalles(self) -> str:
        return (f"Reserva: {self.id_entidad} | {self.cliente.nombre} | "
                f"Servicio: {self.servicio.nombre_servicio} | Duración: {self.duracion} | "
                f"Estado: {self._estado} | Total: ${self._costo_total:.2f}")


# =====================================================================
# 5. MOTOR DE SIMULACIÓN (10 OPERACIONES CONTROLADAS)
# =====================================================================

def ejecutar_simulacion():
    print("=" * 70)
    print("   INICIANDO SIMULACIÓN DE OPERACIONES - SOFTWARE FJ")
    print("=" * 70)

    # Memoria interna (Sin bases de datos)
    clientes_db = []
    servicios_db = []
    reservas_db = []

    # Op 1: Registro de Cliente Válido
    print("\n[Op 1] Registrando cliente válido...")
    try:
        c1 = Cliente("C001", "Carlos Mendoza", "carlos@mail.com")
        clientes_db.append(c1)
        print(f"Éxito: {c1.obtener_detalles()}")
    except SoftwareFJException as e:
        print(f"Error: {e}")

    # Op 2: Registro de Cliente Inválido (Email incorrecto sin @)
    print("\n[Op 2] Registrando cliente con datos inválidos...")
    try:
        c2 = Cliente("C002", "Ana Gómez", "anagomez_mail_com")
        clientes_db.append(c2)
    except SoftwareFJException as e:
        print(f"Excepción controlada esperada: {e}")

    # Op 3: Creación de Servicio Válido
    print("\n[Op 3] Creando servicio de sala válido...")
    try:
        s1 = ReservaSala("S_SALA_01", capacidad=12, costo_hora=50.0)
        servicios_db.append(s1)
        print(f"Éxito: {s1.obtener_detalles()}")
    except SoftwareFJException as e:
        print(f"Error: {e}")

    # Op 4: Creación de Servicio Inválido (Capacidad inconsistente)
    print("\n[Op 4] Creando servicio de sala con parámetros inválidos...")
    try:
        s2 = ReservaSala("S_SALA_02", capacidad=0, costo_hora=45.0) 
        servicios_db.append(s2)
    except SoftwareFJException as e:
        print(f"Excepción controlada esperada: {e}")

    # Op 5: Creación de Servicio con Consultor No Disponible
    print("\n[Op 5] Creando servicio de asesoría (Inactiva por falta de mentor)...")
    try:
        s3 = AsesoriaEspecializada("S_ASES_01", area="Blockchain", costo_hora=120.0, mentor_disponible=False)
        servicios_db.append(s3)
        print(f"Éxito (Guardado en catálogo): {s3.obtener_detalles()}")
    except SoftwareFJException as e:
        print(f"Error: {e}")

    # Op 6: Reserva Exitosa aplicando polimorfismo y descuento opcional
    print("\n[Op 6] Procesando una Reserva Exitosa (Sala por 4 horas con 10% desc.)...")
    try:
        reserva1 = Reserva("R001", clientes_db[0], servicios_db[0], duracion=4)
        reserva1.confirmar_reserva(desc=0.10) 
        reservas_db.append(reserva1)
        print(f"Éxito: {reserva1.obtener_detalles()}")
    except (SoftwareFJException, IndexError) as e:
        print(f"Error en operación: {e}")

    # Op 7: Reserva Fallida debido a Servicio No Disponible (Muestra encadenamiento)
    print("\n[Op 7] Intentando reservar la asesoría que no tiene mentor...")
    try:
        reserva2 = Reserva("R002", clientes_db[0], servicios_db[1], duracion=2)
        reserva2.confirmar_reserva()
        reservas_db.append(reserva2)
    except SoftwareFJException as e:
        print(f"Excepción controlada esperada: {e}")
        if e.__cause__:
            print(f"  -> Causa raíz del encadenamiento: {e.__cause__}")

    # Op 8: Reserva Fallida por cálculo inconsistente (Duración cero)
    print("\n[Op 8] Intentando reservar con duración inválida (0 horas)...")
    try:
        reserva3 = Reserva("R003", clientes_db[0], servicios_db[0], duracion=0)
        reserva3.confirmar_reserva()
        reservas_db.append(reserva3)
    except SoftwareFJException as e:
        print(f"Excepción controlada esperada: {e}")

    # Op 9: Operación No Permitida (Intentar cancelar lo ya cancelado)
    print("\n[Op 9] Intentando forzar doble cancelación de una reserva...")
    try:
        reserva_c = Reserva("R004", clientes_db[0], servicios_db[0], duracion=2)
        reserva_c.cancelar_reserva()
        print(" -> Primera cancelación efectuada con éxito.")
        reserva_c.cancelar_reserva()  # Aquí debe lanzar la excepción
    except SoftwareFJException as e:
        print(f"Excepción controlada esperada: {e}")

    # Op 10: Creación y Flujo Exitoso para Alquiler de Equipos
    print("\n[Op 10] Flujo completo: Registro de Equipo y Reserva Exitosa (>5 días)...")
    try:
        equipo = AlquilerEquipo("S_EQ_01", tipo_equipo="Laptops Mac M2", costo_dia=35.0, stock=5)
        servicios_db.append(equipo)
        
        reserva4 = Reserva("R005", clientes_db[0], equipo, duracion=6) 
        reserva4.confirmar_reserva()
        reservas_db.append(reserva4)
        print(f"Éxito: {reserva4.obtener_detalles()}")
    except SoftwareFJException as e:
        print(f"Error inesperado: {e}")

    # =====================================================================
    # REPORTE FINAL DE CONTROL DE ESTABILIDAD
    # =====================================================================
    print("\n" + "=" * 70)
    print("   SIMULACIÓN FINALIZADA - EL SISTEMA CONTINÚA ACTIVO Y ESTABLE")
    print("=" * 70)
    print(f"Clientes en memoria:                 {len(clientes_db)}")
    print(f"Servicios registrados en catálogo:   {len(servicios_db)}")
    print(f"Reservas procesadas correctamente:   {len(reservas_db)}")
    print("-" * 70)
    print("El archivo 'software_fj_errors.log' se ha actualizado con los eventos.")

if __name__ == "__main__":
    ejecutar_simulacion()