"""
SISTEMA DE GESTIÓN DE INVENTARIOS MEJORADO
==========================================
Versión con persistencia de datos en archivo JSON y manejo completo de excepciones.

Autor: Sistema de Inventario
Fecha: 2026
"""

import json
import os
import sys
from typing import List, Optional


# ==============================================================================
# EXCEPCIONES PERSONALIZADAS
# ==============================================================================

class ErrorArchivoInventario(Exception):
    """Excepción base para errores relacionados con el archivo de inventario."""
    pass


class ErrorLecturaArchivo(ErrorArchivoInventario):
    """Excepción lanzada cuando ocurre un error al leer el archivo de inventario."""
    pass


class ErrorEscrituraArchivo(ErrorArchivoInventario):
    """Excepción lanzada cuando ocurre un error al escribir el archivo de inventario."""
    pass


class ErrorFormatoArchivo(ErrorArchivoInventario):
    """Excepción lanzada cuando el archivo de inventario tiene un formato inválido."""
    pass


class ErrorPermisoArchivo(ErrorArchivoInventario):
    """Excepción lanzada cuando no hay permisos suficientes para acceder al archivo."""
    pass


class ErrorProductoDuplicado(Exception):
    """Excepción lanzada cuando se intenta agregar un producto con ID duplicado."""
    pass


class ErrorProductoNoEncontrado(Exception):
    """Excepción lanzada cuando se intenta operar sobre un producto que no existe."""
    pass


# ==============================================================================
# CLASE PRODUCTO
# ==============================================================================

class Producto:
    """
    Clase que representa un producto en el inventario.
    
    Atributos:
        id_producto (int): Identificador único del producto
        nombre (str): Nombre descriptivo del producto
        cantidad (int): Cantidad disponible en inventario
        precio (float): Precio unitario del producto
    """
    
    def __init__(self, id_producto: int, nombre: str, cantidad: int, precio: float):
        """
        Constructor de la clase Producto.
        
        Args:
            id_producto: ID único del producto
            nombre: Nombre del producto (mínimo 1 carácter)
            cantidad: Cantidad en inventario (debe ser >= 0)
            precio: Precio unitario (debe ser > 0)
        
        Raises:
            ValueError: Si los parámetros no cumplen con las validaciones
        """
        self._validar_id(id_producto)
        self._validar_nombre(nombre)
        self._validar_cantidad(cantidad)
        self._validar_precio(precio)
        
        self._id_producto = id_producto
        self._nombre = nombre.strip()
        self._cantidad = cantidad
        self._precio = precio
    
    # ===== GETTERS =====
    @property
    def id_producto(self) -> int:
        """Retorna el ID del producto."""
        return self._id_producto
    
    @property
    def nombre(self) -> str:
        """Retorna el nombre del producto."""
        return self._nombre
    
    @property
    def cantidad(self) -> int:
        """Retorna la cantidad disponible."""
        return self._cantidad
    
    @property
    def precio(self) -> float:
        """Retorna el precio del producto."""
        return self._precio
    
    # ===== SETTERS =====
    @nombre.setter
    def nombre(self, nuevo_nombre: str):
        """Establece un nuevo nombre para el producto."""
        self._validar_nombre(nuevo_nombre)
        self._nombre = nuevo_nombre.strip()
    
    @cantidad.setter
    def cantidad(self, nueva_cantidad: int):
        """Establece una nueva cantidad para el producto."""
        self._validar_cantidad(nueva_cantidad)
        self._cantidad = nueva_cantidad
    
    @precio.setter
    def precio(self, nuevo_precio: float):
        """Establece un nuevo precio para el producto."""
        self._validar_precio(nuevo_precio)
        self._precio = nuevo_precio
    
    # ===== VALIDACIONES PRIVADAS =====
    @staticmethod
    def _validar_id(id_producto: int):
        """Valida que el ID sea un entero positivo."""
        if not isinstance(id_producto, int) or id_producto <= 0:
            raise ValueError("El ID debe ser un número entero positivo")
    
    @staticmethod
    def _validar_nombre(nombre: str):
        """Valida que el nombre no esté vacío y tenga longitud razonable."""
        if not isinstance(nombre, str) or len(nombre.strip()) == 0:
            raise ValueError("El nombre no puede estar vacío")
        if len(nombre.strip()) > 100:
            raise ValueError("El nombre es demasiado largo (máx. 100 caracteres)")
    
    @staticmethod
    def _validar_cantidad(cantidad: int):
        """Valida que la cantidad sea un entero no negativo."""
        if not isinstance(cantidad, int) or cantidad < 0:
            raise ValueError("La cantidad debe ser un número entero no negativo")
    
    @staticmethod
    def _validar_precio(precio: float):
        """Valida que el precio sea un número positivo."""
        if not isinstance(precio, (int, float)) or precio <= 0:
            raise ValueError("El precio debe ser un número positivo")
    
    # ===== MÉTODOS ADICIONALES =====
    def __str__(self) -> str:
        """Representación en cadena del producto para mostrar en consola."""
        return (f"ID: {self._id_producto:4d} | "
                f"Nombre: {self._nombre:<25} | "
                f"Cantidad: {self._cantidad:4d} | "
                f"Precio: ${self._precio:>8.2f}")
    
    def __repr__(self) -> str:
        """Representación formal del objeto."""
        return f"Producto(id={self._id_producto}, nombre='{self._nombre}', cantidad={self._cantidad}, precio={self._precio})"
    
    def to_dict(self) -> dict:
        """
        Convierte el objeto a un diccionario para serialización JSON.
        
        Returns:
            Diccionario con los atributos del producto
        """
        return {
            "id": self._id_producto,
            "nombre": self._nombre,
            "cantidad": self._cantidad,
            "precio": self._precio
        }
    
    @classmethod
    def from_dict(cls, data: dict):
        """
        Crea una instancia de Producto desde un diccionario.
        Método de clase para deserialización desde JSON.
        
        Args:
            data: Diccionario con los datos del producto
            
        Returns:
            Nueva instancia de Producto
            
        Raises:
            ValueError: Si los datos son inválidos o incompletos
        """
        try:
            return cls(
                id_producto=data['id'],
                nombre=data['nombre'],
                cantidad=data['cantidad'],
                precio=data['precio']
            )
        except KeyError as e:
            raise ValueError(f"Datos incompletos para crear Producto: falta {e}")
        except Exception as e:
            raise ValueError(f"Error al crear Producto desde datos: {e}")


# ==============================================================================
# CLASE INVENTARIO
# ==============================================================================

class Inventario:
    """
    Clase que gestiona la colección de productos en el sistema con persistencia en archivo.
    
    Atributos:
        _productos (List[Producto]): Lista interna que almacena los productos
        _archivo_datos (str): Ruta del archivo JSON donde se almacenan los datos
    """
    
    def __init__(self, archivo_datos: str = "datos/inventario.json"):
        """
        Inicializa el inventario y carga los datos desde el archivo si existe.
        
        Args:
            archivo_datos: Ruta del archivo JSON para persistencia (por defecto: datos/inventario.json)
        """
        self._productos: List[Producto] = []
        self._archivo_datos = archivo_datos
        
        # Crear directorio de datos si no existe
        self._crear_directorio_datos()
        
        # Cargar inventario desde archivo al iniciar
        self.cargar_desde_archivo()
    
    def _crear_directorio_datos(self):
        """Crea el directorio de datos si no existe."""
        directorio = os.path.dirname(self._archivo_datos)
        if directorio and not os.path.exists(directorio):
            try:
                os.makedirs(directorio, exist_ok=True)
            except PermissionError:
                raise ErrorPermisoArchivo(
                    f"No se tienen permisos para crear el directorio: {directorio}"
                )
            except Exception as e:
                raise ErrorEscrituraArchivo(
                    f"Error al crear directorio de datos: {str(e)}"
                )
    
    def cargar_desde_archivo(self) -> bool:
        """
        Carga los productos desde el archivo JSON.
        
        Returns:
            True si la carga fue exitosa, False si el archivo no existe
            
        Raises:
            ErrorLecturaArchivo: Si ocurre un error al leer el archivo
            ErrorFormatoArchivo: Si el archivo tiene un formato JSON inválido
            ErrorPermisoArchivo: Si no hay permisos para leer el archivo
        """
        # Si el archivo no existe, se crea uno vacío y se retorna
        if not os.path.exists(self._archivo_datos):
            print(f"ℹ️  Archivo de inventario no encontrado. Se creará uno nuevo al guardar.")
            self._guardar_en_archivo()  # Crea archivo vacío
            return False
        
        try:
            with open(self._archivo_datos, 'r', encoding='utf-8') as archivo:
                datos = json.load(archivo)
                
                # Validar estructura del archivo
                if not isinstance(datos, list):
                    raise ErrorFormatoArchivo(
                        "El archivo de inventario debe contener una lista de productos"
                    )
                
                # Limpiar inventario actual antes de cargar
                self._productos.clear()
                
                # Cargar productos desde el archivo
                for item in datos:
                    try:
                        producto = Producto.from_dict(item)
                        self._productos.append(producto)
                    except ValueError as e:
                        print(f"⚠️  Advertencia: Producto ignorado por datos inválidos: {e}")
                
                print(f"✅ Inventario cargado exitosamente: {len(self._productos)} productos")
                return True
                
        except json.JSONDecodeError as e:
            raise ErrorFormatoArchivo(f"Archivo JSON corrupto o mal formado: {str(e)}")
        except PermissionError:
            raise ErrorPermisoArchivo(
                f"No se tienen permisos para leer el archivo: {self._archivo_datos}"
            )
        except FileNotFoundError:
            # Este caso ya fue manejado arriba, pero lo mantenemos por seguridad
            return False
        except Exception as e:
            raise ErrorLecturaArchivo(f"Error inesperado al leer el archivo: {str(e)}")
    
    def _guardar_en_archivo(self) -> bool:
        """
        Guarda los productos actuales en el archivo JSON.
        Método privado llamado automáticamente después de cada modificación.
        
        Returns:
            True si el guardado fue exitoso, False en caso de error
            
        Raises:
            ErrorEscrituraArchivo: Si ocurre un error al escribir el archivo
            ErrorPermisoArchivo: Si no hay permisos para escribir el archivo
        """
        try:
            # Preparar datos para guardar
            datos = [producto.to_dict() for producto in self._productos]
            
            # Escribir en archivo con formato legible
            with open(self._archivo_datos, 'w', encoding='utf-8') as archivo:
                json.dump(datos, archivo, indent=2, ensure_ascii=False)
            
            return True
            
        except PermissionError:
            raise ErrorPermisoArchivo(
                f"No se tienen permisos para escribir en el archivo: {self._archivo_datos}"
            )
        except IOError as e:
            raise ErrorEscrituraArchivo(f"Error de E/S al escribir el archivo: {str(e)}")
        except Exception as e:
            raise ErrorEscrituraArchivo(f"Error inesperado al guardar el archivo: {str(e)}")
    
    def agregar_producto(self, producto: Producto) -> bool:
        """
        Añade un nuevo producto al inventario y guarda los cambios en el archivo.
        
        Args:
            producto: Instancia de Producto a agregar
            
        Returns:
            True si se agregó exitosamente, False si el ID ya existe
            
        Raises:
            TypeError: Si el argumento no es una instancia de Producto
            ErrorProductoDuplicado: Si el ID del producto ya existe
            ErrorEscrituraArchivo: Si falla la escritura en el archivo
        """
        if not isinstance(producto, Producto):
            raise TypeError("El argumento debe ser una instancia de Producto")
        
        # Validar ID único
        if self.buscar_por_id(producto.id_producto) is not None:
            raise ErrorProductoDuplicado(
                f"Ya existe un producto con ID {producto.id_producto}"
            )
        
        self._productos.append(producto)
        
        # Guardar cambios en archivo
        if self._guardar_en_archivo():
            return True
        else:
            # Si falla el guardado, revertir la operación
            self._productos.remove(producto)
            return False
    
    def eliminar_producto(self, id_producto: int) -> bool:
        """
        Elimina un producto del inventario por su ID y guarda los cambios.
        
        Args:
            id_producto: ID del producto a eliminar
            
        Returns:
            True si se eliminó exitosamente, False si no se encontró
            
        Raises:
            ErrorProductoNoEncontrado: Si el producto no existe
            ErrorEscrituraArchivo: Si falla la escritura en el archivo
        """
        producto = self.buscar_por_id(id_producto)
        if producto is None:
            raise ErrorProductoNoEncontrado(
                f"No se encontró ningún producto con ID {id_producto}"
            )
        
        self._productos.remove(producto)
        
        # Guardar cambios en archivo
        return self._guardar_en_archivo()
    
    def actualizar_cantidad(self, id_producto: int, nueva_cantidad: int) -> bool:
        """
        Actualiza la cantidad de un producto existente y guarda los cambios.
        
        Args:
            id_producto: ID del producto a actualizar
            nueva_cantidad: Nueva cantidad a establecer
            
        Returns:
            True si se actualizó exitosamente, False si no se encontró el producto
            
        Raises:
            ErrorProductoNoEncontrado: Si el producto no existe
            ValueError: Si la nueva cantidad es inválida
            ErrorEscrituraArchivo: Si falla la escritura en el archivo
        """
        producto = self.buscar_por_id(id_producto)
        if producto is None:
            raise ErrorProductoNoEncontrado(
                f"No se encontró ningún producto con ID {id_producto}"
            )
        
        producto.cantidad = nueva_cantidad
        
        # Guardar cambios en archivo
        return self._guardar_en_archivo()
    
    def actualizar_precio(self, id_producto: int, nuevo_precio: float) -> bool:
        """
        Actualiza el precio de un producto existente y guarda los cambios.
        
        Args:
            id_producto: ID del producto a actualizar
            nuevo_precio: Nuevo precio a establecer
            
        Returns:
            True si se actualizó exitosamente, False si no se encontró el producto
            
        Raises:
            ErrorProductoNoEncontrado: Si el producto no existe
            ValueError: Si el nuevo precio es inválido
            ErrorEscrituraArchivo: Si falla la escritura en el archivo
        """
        producto = self.buscar_por_id(id_producto)
        if producto is None:
            raise ErrorProductoNoEncontrado(
                f"No se encontró ningún producto con ID {id_producto}"
            )
        
        producto.precio = nuevo_precio
        
        # Guardar cambios en archivo
        return self._guardar_en_archivo()
    
    def buscar_por_id(self, id_producto: int) -> Optional[Producto]:
        """
        Busca un producto por su ID.
        
        Args:
            id_producto: ID a buscar
            
        Returns:
            Producto si se encuentra, None en caso contrario
        """
        for producto in self._productos:
            if producto.id_producto == id_producto:
                return producto
        return None
    
    def buscar_por_nombre(self, nombre_busqueda: str) -> List[Producto]:
        """
        Busca productos cuyo nombre contenga la cadena proporcionada (búsqueda parcial e insensible a mayúsculas).
        
        Args:
            nombre_busqueda: Cadena a buscar dentro de los nombres de productos
            
        Returns:
            Lista de productos que coinciden con la búsqueda (vacía si no hay coincidencias)
        """
        if not nombre_busqueda or not isinstance(nombre_busqueda, str):
            return []
        
        termino = nombre_busqueda.strip().lower()
        return [
            producto for producto in self._productos
            if termino in producto.nombre.lower()
        ]
    
    def obtener_todos(self) -> List[Producto]:
        """
        Retorna una copia de la lista completa de productos.
        
        Returns:
            Lista con todos los productos del inventario
        """
        return self._productos.copy()
    
    def esta_vacio(self) -> bool:
        """Verifica si el inventario está vacío."""
        return len(self._productos) == 0
    
    def obtener_tamaño(self) -> int:
        """Retorna la cantidad de productos en el inventario."""
        return len(self._productos)
    
    def obtener_ruta_archivo(self) -> str:
        """Retorna la ruta del archivo de datos."""
        return self._archivo_datos


# ==============================================================================
# CLASE MENÚ INVENTARIO
# ==============================================================================

class MenuInventario:
    """
    Clase que gestiona la interfaz de usuario en consola.
    Proporciona un menú interactivo para operar con el inventario.
    """
    
    def __init__(self):
        """Inicializa el menú con un inventario vacío."""
        self.inventario = None
        self.opciones = {
            '1': self.agregar_producto,
            '2': self.eliminar_producto,
            '3': self.actualizar_producto,
            '4': self.buscar_producto,
            '5': self.listar_inventario,
            '6': self.mostrar_info_archivo,
            '7': self.salir
        }
        self._inicializar_inventario()
    
    def _inicializar_inventario(self):
        """Inicializa el inventario con manejo de errores."""
        print(self.colorear("\n🚀 Iniciando Sistema de Gestión de Inventarios...", 'azul'))
        print(self.colorear("="*60, 'azul'))
        
        try:
            self.inventario = Inventario()
            print(self.colorear("✅ Sistema iniciado correctamente\n", 'verde'))
        except ErrorPermisoArchivo as e:
            print(self.colorear(f"\n❌ ERROR CRÍTICO: {e}", 'rojo'))
            print(self.colorear("No se pueden crear/leer archivos. Verifique los permisos.", 'rojo'))
            sys.exit(1)
        except ErrorArchivoInventario as e:
            print(self.colorear(f"\n⚠️  Advertencia: {e}", 'amarillo'))
            print(self.colorear("Se iniciará con un inventario vacío.\n", 'amarillo'))
            self.inventario = Inventario()  # Intentar nuevamente
        except Exception as e:
            print(self.colorear(f"\n❌ ERROR INESPERADO: {e}", 'rojo'))
            sys.exit(1)
    
    def mostrar_menu(self):
        """Muestra el menú principal con opciones disponibles."""
        print("\n" + "="*60)
        print(" " * 15 + "SISTEMA DE GESTIÓN DE INVENTARIOS")
        print(" " * 18 + "CON PERSISTENCIA DE DATOS")
        print("="*60)
        print("1. Añadir nuevo producto")
        print("2. Eliminar producto por ID")
        print("3. Actualizar producto (cantidad o precio)")
        print("4. Buscar producto por nombre")
        print("5. Listar todos los productos")
        print("6. Mostrar información del archivo")
        print("7. Salir del sistema")
        print("="*60)
        print(f"📦 Productos en inventario: {self.inventario.obtener_tamaño()}")
    
    def ejecutar(self):
        """Ejecuta el bucle principal del menú."""
        while True:
            self.mostrar_menu()
            opcion = input("\nSeleccione una opción (1-7): ").strip()
            accion = self.opciones.get(opcion)
            if accion:
                accion()
            else:
                print(self.colorear("\n❌ Opción inválida. Por favor seleccione una opción del 1 al 7.", 'rojo'))
    
    def agregar_producto(self):
        """Gestiona el proceso de añadir un nuevo producto."""
        print("\n--- AÑADIR NUEVO PRODUCTO ---")
        
        # Validar ID
        while True:
            try:
                id_producto = int(input("ID del producto (número positivo): ").strip())
                if id_producto <= 0:
                    print(self.colorear("❌ El ID debe ser un número positivo", 'rojo'))
                    continue
                
                # Verificar unicidad antes de crear el objeto
                if self.inventario.buscar_por_id(id_producto):
                    print(self.colorear(f"❌ Ya existe un producto con ID {id_producto}", 'rojo'))
                    continue
                break
            except ValueError:
                print(self.colorear("❌ Por favor ingrese un número entero válido", 'rojo'))
        
        # Validar nombre
        while True:
            nombre = input("Nombre del producto: ").strip()
            if len(nombre) == 0:
                print(self.colorear("❌ El nombre no puede estar vacío", 'rojo'))
                continue
            if len(nombre) > 100:
                print(self.colorear("❌ El nombre es demasiado largo (máx. 100 caracteres)", 'rojo'))
                continue
            break
        
        # Validar cantidad
        while True:
            try:
                cantidad = int(input("Cantidad inicial: ").strip())
                if cantidad < 0:
                    print(self.colorear("❌ La cantidad no puede ser negativa", 'rojo'))
                    continue
                break
            except ValueError:
                print(self.colorear("❌ Por favor ingrese un número entero válido", 'rojo'))
        
        # Validar precio
        while True:
            try:
                precio = float(input("Precio unitario ($): ").strip())
                if precio <= 0:
                    print(self.colorear("❌ El precio debe ser mayor a cero", 'rojo'))
                    continue
                break
            except ValueError:
                print(self.colorear("❌ Por favor ingrese un número válido", 'rojo'))
        
        # Crear y agregar producto con manejo de excepciones
        try:
            producto = Producto(id_producto, nombre, cantidad, precio)
            self.inventario.agregar_producto(producto)
            print(self.colorear(f"\n✅ Producto '{nombre}' agregado exitosamente con ID {id_producto}", 'verde'))
            print(self.colorear("💾 Los cambios han sido guardados en el archivo de inventario.", 'azul'))
        except ErrorProductoDuplicado as e:
            print(self.colorear(f"\n❌ {e}", 'rojo'))
        except ErrorEscrituraArchivo as e:
            print(self.colorear(f"\n❌ Error al guardar en archivo: {e}", 'rojo'))
            print(self.colorear("⚠️  El producto fue agregado temporalmente pero no se pudo persistir.", 'amarillo'))
        except Exception as e:
            print(self.colorear(f"\n❌ Error inesperado: {str(e)}", 'rojo'))
    
    def eliminar_producto(self):
        """Gestiona el proceso de eliminación de un producto por ID."""
        print("\n--- ELIMINAR PRODUCTO ---")
        
        if self.inventario.esta_vacio():
            print(self.colorear("⚠️  El inventario está vacío. No hay productos para eliminar.", 'amarillo'))
            return
        
        while True:
            try:
                id_producto = int(input("ID del producto a eliminar: ").strip())
                if id_producto <= 0:
                    print(self.colorear("❌ El ID debe ser un número positivo", 'rojo'))
                    continue
                break
            except ValueError:
                print(self.colorear("❌ Por favor ingrese un número entero válido", 'rojo'))
        
        try:
            self.inventario.eliminar_producto(id_producto)
            print(self.colorear(f"\n✅ Producto con ID {id_producto} eliminado exitosamente", 'verde'))
            print(self.colorear("💾 Los cambios han sido guardados en el archivo de inventario.", 'azul'))
        except ErrorProductoNoEncontrado as e:
            print(self.colorear(f"\n❌ {e}", 'rojo'))
        except ErrorEscrituraArchivo as e:
            print(self.colorear(f"\n❌ Error al guardar en archivo: {e}", 'rojo'))
        except Exception as e:
            print(self.colorear(f"\n❌ Error inesperado: {str(e)}", 'rojo'))
    
    def actualizar_producto(self):
        """Gestiona la actualización de cantidad o precio de un producto."""
        print("\n--- ACTUALIZAR PRODUCTO ---")
        
        if self.inventario.esta_vacio():
            print(self.colorear("⚠️  El inventario está vacío. No hay productos para actualizar.", 'amarillo'))
            return
        
        while True:
            try:
                id_producto = int(input("ID del producto a actualizar: ").strip())
                if id_producto <= 0:
                    print(self.colorear("❌ El ID debe ser un número positivo", 'rojo'))
                    continue
                break
            except ValueError:
                print(self.colorear("❌ Por favor ingrese un número entero válido", 'rojo'))
        
        try:
            producto = self.inventario.buscar_por_id(id_producto)
            if not producto:
                raise ErrorProductoNoEncontrado(
                    f"No se encontró ningún producto con ID {id_producto}"
                )
            
            print(f"\nProducto seleccionado: {producto.nombre}")
            print("¿Qué desea actualizar?")
            print("1. Cantidad")
            print("2. Precio")
            print("3. Ambos")
            
            opcion = input("Seleccione una opción (1-3): ").strip()
            
            actualizado = False
            
            if opcion in ('1', '3'):
                while True:
                    try:
                        nueva_cantidad = int(input("Nueva cantidad: ").strip())
                        if nueva_cantidad < 0:
                            print(self.colorear("❌ La cantidad no puede ser negativa", 'rojo'))
                            continue
                        self.inventario.actualizar_cantidad(id_producto, nueva_cantidad)
                        print(self.colorear(f"✅ Cantidad actualizada a {nueva_cantidad}", 'verde'))
                        actualizado = True
                        break
                    except ValueError:
                        print(self.colorear("❌ Por favor ingrese un número entero válido", 'rojo'))
            
            if opcion in ('2', '3'):
                while True:
                    try:
                        nuevo_precio = float(input("Nuevo precio ($): ").strip())
                        if nuevo_precio <= 0:
                            print(self.colorear("❌ El precio debe ser mayor a cero", 'rojo'))
                            continue
                        self.inventario.actualizar_precio(id_producto, nuevo_precio)
                        print(self.colorear(f"✅ Precio actualizado a ${nuevo_precio:.2f}", 'verde'))
                        actualizado = True
                        break
                    except ValueError:
                        print(self.colorear("❌ Por favor ingrese un número válido", 'rojo'))
            
            if actualizado:
                print(self.colorear("💾 Los cambios han sido guardados en el archivo de inventario.", 'azul'))
        
        except ErrorProductoNoEncontrado as e:
            print(self.colorear(f"\n❌ {e}", 'rojo'))
        except ErrorEscrituraArchivo as e:
            print(self.colorear(f"\n❌ Error al guardar en archivo: {e}", 'rojo'))
        except Exception as e:
            print(self.colorear(f"\n❌ Error inesperado: {str(e)}", 'rojo'))
    
    def buscar_producto(self):
        """Gestiona la búsqueda de productos por nombre (coincidencia parcial)."""
        print("\n--- BUSCAR PRODUCTO POR NOMBRE ---")
        
        if self.inventario.esta_vacio():
            print(self.colorear("⚠️  El inventario está vacío. No hay productos para buscar.", 'amarillo'))
            return
        
        termino = input("Ingrese el nombre o parte del nombre a buscar: ").strip()
        
        if not termino:
            print(self.colorear("❌ El término de búsqueda no puede estar vacío", 'rojo'))
            return
        
        try:
            resultados = self.inventario.buscar_por_nombre(termino)
            
            if resultados:
                print(self.colorear(f"\n✅ Se encontraron {len(resultados)} resultado(s):", 'verde'))
                print("-" * 70)
                for producto in resultados:
                    print(producto)
                print("-" * 70)
            else:
                print(self.colorear(f"\n❌ No se encontraron productos que coincidan con '{termino}'", 'rojo'))
        except Exception as e:
            print(self.colorear(f"\n❌ Error durante la búsqueda: {str(e)}", 'rojo'))
    
    def listar_inventario(self):
        """Muestra todos los productos del inventario."""
        print("\n--- INVENTARIO COMPLETO ---")
        
        try:
            productos = self.inventario.obtener_todos()
            
            if not productos:
                print(self.colorear("📦 El inventario está vacío.", 'amarillo'))
                return
            
            print(f"\nTotal de productos: {len(productos)}\n")
            print("-" * 70)
            print(f"{'ID':<6} | {'NOMBRE':<25} | {'CANTIDAD':<10} | {'PRECIO':<12}")
            print("-" * 70)
            
            # Ordenar por ID para mejor presentación
            for producto in sorted(productos, key=lambda p: p.id_producto):
                print(f"{producto.id_producto:<6} | {producto.nombre:<25} | {producto.cantidad:<10} | ${producto.precio:<11.2f}")
            
            print("-" * 70)
            print(self.colorear(f"\n💾 Datos cargados desde: {self.inventario.obtener_ruta_archivo()}", 'azul'))
        
        except Exception as e:
            print(self.colorear(f"\n❌ Error al listar inventario: {str(e)}", 'rojo'))
    
    def mostrar_info_archivo(self):
        """Muestra información detallada sobre el archivo de inventario."""
        print("\n--- INFORMACIÓN DEL ARCHIVO DE INVENTARIO ---")
        
        ruta = self.inventario.obtener_ruta_archivo()
        
        print(f"\n📁 Ruta del archivo: {ruta}")
        
        if os.path.exists(ruta):
            tamaño = os.path.getsize(ruta)
            print(self.colorear(f"✅ Estado: Archivo existente", 'verde'))
            print(f"📊 Tamaño: {tamaño} bytes")
            print(f"📦 Productos en memoria: {self.inventario.obtener_tamaño()}")
            
            # Mostrar contenido del archivo (primeros 500 caracteres)
            try:
                with open(ruta, 'r', encoding='utf-8') as f:
                    contenido = f.read()
                    print(f"\n📋 Contenido del archivo (JSON):")
                    print("-" * 70)
                    print(contenido[:500] + "..." if len(contenido) > 500 else contenido)
                    print("-" * 70)
            except Exception as e:
                print(self.colorear(f"❌ No se pudo leer el contenido: {e}", 'rojo'))
        else:
            print(self.colorear("⚠️  Estado: Archivo no encontrado (se creará al guardar)", 'amarillo'))
    
    def salir(self):
        """Finaliza la ejecución del programa."""
        print("\n" + "="*60)
        print(" " * 18 + "¡GRACIAS POR USAR EL SISTEMA!")
        print(" " * 15 + "Todos los datos han sido guardados")
        print("="*60 + "\n")
        sys.exit(0)
    
    @staticmethod
    def colorear(texto: str, color: str) -> str:
        """
        Aplica colores ANSI al texto para mejorar la experiencia visual.
        Funciona en terminales que soporten códigos ANSI (la mayoría modernas).
        """
        colores = {
            'verde': '\033[92m',
            'rojo': '\033[91m',
            'amarillo': '\033[93m',
            'azul': '\033[94m',
            'reset': '\033[0m'
        }
        return f"{colores.get(color, '')}{texto}{colores['reset']}"


# ==============================================================================
# PUNTO DE ENTRADA PRINCIPAL
# ==============================================================================

if __name__ == "__main__":
    """
    Punto de entrada del programa.
    Inicializa el menú y comienza la ejecución del sistema.
    """
    # Inicializar y ejecutar el menú
    menu = MenuInventario()
    menu.ejecutar()