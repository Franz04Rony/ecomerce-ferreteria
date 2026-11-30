-- Esquema de la base de datos. Fuente de verdad: .claude/docs/backend.md §3
--
-- Dos formas de aplicarlo:
--   1) python database/init_db.py   (usa DB_NAME del .env, crea admin y datos de ejemplo)
--   2) MySQL Workbench: abrir este archivo y ejecutarlo completo (rayo ⚡). Luego seed.sql.
-- init_db.py ignora las líneas CREATE DATABASE y USE de abajo (usa el nombre del .env).

CREATE DATABASE IF NOT EXISTS ferreteria CHARACTER SET utf8mb4 COLLATE utf8mb4_spanish_ci;
USE ferreteria;

CREATE TABLE IF NOT EXISTS usuarios (
  id_usuario     INT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
  nombre         VARCHAR(100) NOT NULL,
  correo         VARCHAR(120) NOT NULL UNIQUE,
  password_hash  VARCHAR(255) NOT NULL,
  activo         TINYINT(1)   NOT NULL DEFAULT 1,
  creado_en      DATETIME     NOT NULL DEFAULT CURRENT_TIMESTAMP
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS clientes (
  id_cliente        INT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
  tipo_documento    ENUM('DNI','RUC','CE') NOT NULL,
  numero_documento  VARCHAR(12)  NOT NULL UNIQUE,
  nombres           VARCHAR(100) NOT NULL,
  apellidos         VARCHAR(100) NULL,
  razon_social      VARCHAR(150) NULL,
  telefono          VARCHAR(15)  NOT NULL,
  correo            VARCHAR(120) NULL,
  direccion         VARCHAR(200) NOT NULL,
  distrito          VARCHAR(60)  NOT NULL,
  creado_en         DATETIME     NOT NULL DEFAULT CURRENT_TIMESTAMP,
  actualizado_en    DATETIME     NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS categorias (
  id_categoria  INT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
  nombre        VARCHAR(80)  NOT NULL UNIQUE,
  slug          VARCHAR(80)  NOT NULL UNIQUE,
  descripcion   TEXT         NULL,
  imagen        VARCHAR(255) NULL,
  activo        TINYINT(1)   NOT NULL DEFAULT 1,
  creado_en     DATETIME     NOT NULL DEFAULT CURRENT_TIMESTAMP
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS atributos (
  id_atributo   INT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
  id_categoria  INT UNSIGNED NOT NULL,
  nombre        VARCHAR(50)  NOT NULL,
  unidad        VARCHAR(10)  NOT NULL,
  filtrable     TINYINT(1)   NOT NULL DEFAULT 1,
  orden         TINYINT UNSIGNED NOT NULL DEFAULT 0,
  UNIQUE KEY uq_atributo_categoria (id_categoria, nombre),
  CONSTRAINT fk_atributos_categoria FOREIGN KEY (id_categoria) REFERENCES categorias (id_categoria)
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS productos (
  id_producto   INT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
  codigo        VARCHAR(30)   NOT NULL UNIQUE,
  nombre        VARCHAR(150)  NOT NULL,
  descripcion   TEXT          NULL,
  id_categoria  INT UNSIGNED  NOT NULL,
  marca         VARCHAR(60)   NULL,
  material      VARCHAR(60)   NULL,
  norma         VARCHAR(60)   NULL,
  unidad_base   ENUM('unidad','metro','kg','plancha','caja') NOT NULL,
  precio_base   DECIMAL(10,2) NOT NULL,
  stock         DECIMAL(10,3) NOT NULL DEFAULT 0,
  stock_minimo  DECIMAL(10,3) NOT NULL DEFAULT 0,
  peso_kg       DECIMAL(10,3) NULL,
  imagen        VARCHAR(255)  NULL,
  destacado     TINYINT(1)    NOT NULL DEFAULT 0,
  activo        TINYINT(1)    NOT NULL DEFAULT 1,
  creado_en     DATETIME      NOT NULL DEFAULT CURRENT_TIMESTAMP,
  KEY idx_productos_categoria (id_categoria, activo),
  KEY idx_productos_nombre (nombre),
  CONSTRAINT fk_productos_categoria FOREIGN KEY (id_categoria) REFERENCES categorias (id_categoria),
  CONSTRAINT chk_productos_precio CHECK (precio_base >= 0),
  CONSTRAINT chk_productos_stock CHECK (stock >= 0)
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS producto_atributos (
  id_producto  INT UNSIGNED  NOT NULL,
  id_atributo  INT UNSIGNED  NOT NULL,
  valor        DECIMAL(10,3) NOT NULL,
  PRIMARY KEY (id_producto, id_atributo),
  KEY idx_atributo_valor (id_atributo, valor),
  CONSTRAINT fk_pa_producto FOREIGN KEY (id_producto) REFERENCES productos (id_producto) ON DELETE CASCADE,
  CONSTRAINT fk_pa_atributo FOREIGN KEY (id_atributo) REFERENCES atributos (id_atributo) ON DELETE CASCADE
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS presentaciones (
  id_presentacion    INT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
  id_producto        INT UNSIGNED  NOT NULL,
  nombre             VARCHAR(40)   NOT NULL,
  factor             DECIMAL(10,3) NOT NULL,
  precio             DECIMAL(10,2) NULL,
  es_predeterminada  TINYINT(1)    NOT NULL DEFAULT 0,
  activo             TINYINT(1)    NOT NULL DEFAULT 1,
  CONSTRAINT fk_presentaciones_producto FOREIGN KEY (id_producto) REFERENCES productos (id_producto),
  CONSTRAINT chk_presentaciones_factor CHECK (factor > 0)
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS pedidos (
  id_pedido          INT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
  codigo             VARCHAR(12)   NOT NULL UNIQUE,
  tipo               ENUM('pedido','cotizacion') NOT NULL DEFAULT 'pedido',
  id_cliente         INT UNSIGNED  NOT NULL,
  fecha              DATETIME      NOT NULL DEFAULT CURRENT_TIMESTAMP,
  estado             ENUM('pendiente','confirmado','en_preparacion','despachado','entregado','cancelado','rechazado')
                     NOT NULL DEFAULT 'pendiente',
  subtotal           DECIMAL(10,2) NOT NULL,
  descuento          DECIMAL(10,2) NOT NULL DEFAULT 0,
  total              DECIMAL(10,2) NOT NULL,
  nombre_contacto    VARCHAR(200)  NOT NULL,
  telefono_contacto  VARCHAR(15)   NOT NULL,
  direccion_entrega  VARCHAR(200)  NOT NULL,
  observaciones      TEXT          NULL,
  KEY idx_pedidos_cliente (id_cliente, fecha),
  KEY idx_pedidos_estado (estado),
  CONSTRAINT fk_pedidos_cliente FOREIGN KEY (id_cliente) REFERENCES clientes (id_cliente)
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS detalle_pedido (
  id_detalle       INT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
  id_pedido        INT UNSIGNED  NOT NULL,
  id_producto      INT UNSIGNED  NOT NULL,
  id_presentacion  INT UNSIGNED  NOT NULL,
  descripcion      VARCHAR(200)  NOT NULL,
  cantidad         DECIMAL(10,3) NOT NULL,
  factor           DECIMAL(10,3) NOT NULL,
  cantidad_base    DECIMAL(10,3) NOT NULL,
  precio_unitario  DECIMAL(10,2) NOT NULL,
  subtotal         DECIMAL(10,2) NOT NULL,
  CONSTRAINT fk_detalle_pedido FOREIGN KEY (id_pedido) REFERENCES pedidos (id_pedido),
  CONSTRAINT fk_detalle_producto FOREIGN KEY (id_producto) REFERENCES productos (id_producto),
  CONSTRAINT fk_detalle_presentacion FOREIGN KEY (id_presentacion) REFERENCES presentaciones (id_presentacion)
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS pedido_estados (
  id          INT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
  id_pedido   INT UNSIGNED NOT NULL,
  estado      ENUM('pendiente','confirmado','en_preparacion','despachado','entregado','cancelado','rechazado') NOT NULL,
  comentario  VARCHAR(200) NULL,
  id_usuario  INT UNSIGNED NULL,
  fecha       DATETIME     NOT NULL DEFAULT CURRENT_TIMESTAMP,
  KEY idx_pedido_estados_pedido (id_pedido, fecha),
  CONSTRAINT fk_pe_pedido FOREIGN KEY (id_pedido) REFERENCES pedidos (id_pedido),
  CONSTRAINT fk_pe_usuario FOREIGN KEY (id_usuario) REFERENCES usuarios (id_usuario)
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS movimientos_inventario (
  id_movimiento     INT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
  id_producto       INT UNSIGNED  NOT NULL,
  tipo              ENUM('entrada','salida','ajuste') NOT NULL,
  cantidad          DECIMAL(10,3) NOT NULL,
  stock_resultante  DECIMAL(10,3) NOT NULL,
  motivo            VARCHAR(150)  NOT NULL,
  id_pedido         INT UNSIGNED  NULL,
  id_usuario        INT UNSIGNED  NOT NULL,
  fecha             DATETIME      NOT NULL DEFAULT CURRENT_TIMESTAMP,
  KEY idx_movimientos_producto (id_producto, fecha),
  CONSTRAINT fk_mi_producto FOREIGN KEY (id_producto) REFERENCES productos (id_producto),
  CONSTRAINT fk_mi_pedido FOREIGN KEY (id_pedido) REFERENCES pedidos (id_pedido),
  CONSTRAINT fk_mi_usuario FOREIGN KEY (id_usuario) REFERENCES usuarios (id_usuario)
) ENGINE=InnoDB;
