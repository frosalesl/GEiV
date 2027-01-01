CREATE DATABASE IF NOT EXISTS geiv_db CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
USE geiv_db;

-- 1. roles
CREATE TABLE roles (
    id_rol INT AUTO_INCREMENT PRIMARY KEY,
    nombre_rol VARCHAR(50) NOT NULL UNIQUE,
    descripcion VARCHAR(255) NOT NULL
);

-- 2. usuarios
CREATE TABLE usuarios (
    id_usuario INT AUTO_INCREMENT PRIMARY KEY,
    id_rol INT NOT NULL,
    nombre VARCHAR(100) NOT NULL,
    correo VARCHAR(100) NOT NULL UNIQUE,
    nombre_usuario VARCHAR(60) NOT NULL UNIQUE,
    contrasena_hash VARCHAR(255) NOT NULL,
    estado ENUM('Activo','Inactivo') NOT NULL DEFAULT 'Activo',
    intentos_fallidos TINYINT UNSIGNED NOT NULL DEFAULT 0,
    bloqueado_hasta DATETIME NULL,
    fecha_creacion DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT fk_usuarios_roles FOREIGN KEY (id_rol) REFERENCES roles(id_rol)
);

-- 3. instituciones
CREATE TABLE instituciones (
    id_institucion INT AUTO_INCREMENT PRIMARY KEY,
    nombre VARCHAR(150) NOT NULL,
    tipo_institucion VARCHAR(50) NOT NULL,
    nombre_contacto VARCHAR(100) NOT NULL,
    correo_contacto VARCHAR(100) NOT NULL,
    telefono_contacto VARCHAR(30) NULL
);

-- 4. convenios
CREATE TABLE convenios (
    id_convenio INT AUTO_INCREMENT PRIMARY KEY,
    id_institucion INT NOT NULL,
    nombre_convenio VARCHAR(200) NOT NULL,
    fecha_firma DATE NULL,
    fecha_inicio DATE NOT NULL,
    fecha_termino DATE NOT NULL,
    estado ENUM('Vigente','Por vencer','Vencido','Cerrado') NOT NULL DEFAULT 'Vigente',
    numero_resolucion_aprobacion VARCHAR(50) NOT NULL,
    fecha_resolucion_aprobacion DATE NOT NULL,
    INDEX idx_convenios_termino (fecha_termino),
    INDEX idx_convenios_estado (estado),
    CONSTRAINT fk_convenios_instituciones FOREIGN KEY (id_institucion) REFERENCES instituciones(id_institucion)
);

-- 5. actualizaciones_convenios
CREATE TABLE actualizaciones_convenios (
    id_actualizacion INT AUTO_INCREMENT PRIMARY KEY,
    id_convenio INT NOT NULL,
    tipo_actualizacion ENUM('Modificación','Renovación','Cierre por vencimiento','Término anticipado') NOT NULL,
    fecha_registro DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    nueva_fecha_inicio DATE NULL,
    nueva_fecha_termino DATE NULL,
    numero_resolucion VARCHAR(50) NOT NULL,
    fecha_resolucion DATE NOT NULL,
    observaciones TEXT NULL,
    CONSTRAINT fk_actualizaciones_convenios FOREIGN KEY (id_convenio) REFERENCES convenios(id_convenio)
);

-- 6. actividades
CREATE TABLE actividades (
    id_actividad INT AUTO_INCREMENT PRIMARY KEY,
    id_convenio INT NOT NULL,
    nombre_actividad VARCHAR(200) NOT NULL,
    anio YEAR NOT NULL,
    mes_programado TINYINT NOT NULL,
    estado ENUM('Programada','Ejecutada','No ejecutada') NOT NULL DEFAULT 'Programada',
    apoyo_gestion_asistencial BOOLEAN NOT NULL DEFAULT FALSE,
    numero_resolucion_autorizacion VARCHAR(50) NULL,
    fecha_resolucion_autorizacion DATE NULL,
    fecha_ejecucion DATE NULL,
    numero_resolucion_cierre VARCHAR(50) NULL,
    fecha_resolucion_cierre DATE NULL,
    INDEX idx_actividades_anio (anio),
    INDEX idx_actividades_estado (estado),
    INDEX idx_actividades_apoyo (apoyo_gestion_asistencial),
    CONSTRAINT chk_actividades_mes CHECK (mes_programado BETWEEN 1 AND 12),
    CONSTRAINT fk_actividades_convenios FOREIGN KEY (id_convenio) REFERENCES convenios(id_convenio)
);

-- 7. oficios_actividades (1:0..1 asegurada con UNIQUE)
CREATE TABLE oficios_actividades (
    id_oficio INT AUTO_INCREMENT PRIMARY KEY,
    id_actividad INT NOT NULL UNIQUE,
    numero_oficio VARCHAR(50) NOT NULL,
    fecha_oficio DATE NOT NULL,
    observaciones TEXT NULL,
    CONSTRAINT fk_oficios_actividades FOREIGN KEY (id_actividad) REFERENCES actividades(id_actividad)
);

-- 8. historial_cambios
CREATE TABLE historial_cambios (
    id_historial INT AUTO_INCREMENT PRIMARY KEY,
    id_usuario INT NOT NULL,
    accion VARCHAR(50) NOT NULL,
    entidad_afectada VARCHAR(60) NOT NULL,
    id_registro_afectado INT NOT NULL,
    fecha_hora DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    descripcion VARCHAR(255) NOT NULL,
    INDEX idx_historial_fecha (fecha_hora),
    CONSTRAINT fk_historial_usuarios FOREIGN KEY (id_usuario) REFERENCES usuarios(id_usuario)
);

-- Carga inicial de roles
INSERT INTO roles (nombre_rol, descripcion) VALUES
('Administrador', 'Gestiona cuentas y accesos; puede registrar, modificar y consultar'),
('Gestor', 'Registra, modifica y consulta convenios y actividades'),
('Visualizador de Subrogancia', 'Consulta general de solo lectura'),
('Visualizador de Control de Gestión', 'Consulta de actividades de apoyo a la gestión asistencial');
