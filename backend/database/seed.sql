-- Datos de ejemplo para desarrollo. init_db.py solo los carga si la tabla productos está vacía.
-- El administrador inicial NO está aquí: lo crea init_db.py con los datos ADMIN_* del .env (contraseña hasheada).
-- Importante: no usar punto y coma dentro de los textos (init_db.py separa las sentencias por punto y coma).
-- En Workbench: ejecutar después de schema.sql. init_db.py ignora la línea USE.

USE ferreteria;

INSERT INTO categorias (id_categoria, nombre, slug, descripcion) VALUES
 (1, 'Perfiles cuadrados', 'perfiles-cuadrados', 'Tubos de sección cuadrada y rectangular para estructuras, puertas y rejas.'),
 (2, 'Perfiles redondos',  'perfiles-redondos',  'Tubos de sección circular para barandas, estructuras y muebles.'),
 (3, 'Ángulos',            'angulos',            'Perfiles en L para marcos, soportes y estructuras ligeras.'),
 (4, 'Platinas',           'platinas',           'Barras planas para refuerzos, rejas y trabajos de herrería.'),
 (5, 'Planchas',           'planchas',           'Planchas de acero LAF, LAC y galvanizadas.'),
 (6, 'Canales U',          'canales-u',          'Perfiles en U para estructuras y techos.'),
 (7, 'Vigas H',            'vigas-h',            'Perfiles estructurales en H para naves y estructuras pesadas.'),
 (8, 'Electrodos',         'electrodos',         'Electrodos para soldadura de arco eléctrico.'),
 (9, 'Discos de corte',    'discos-de-corte',    'Discos abrasivos para amoladora.');

INSERT INTO atributos (id_atributo, id_categoria, nombre, unidad, filtrable, orden) VALUES
 (1, 1, 'Ancho', 'mm', 1, 1), (2, 1, 'Alto', 'mm', 1, 2), (3, 1, 'Espesor', 'mm', 1, 3), (4, 1, 'Longitud', 'm', 0, 4),
 (5, 2, 'Diámetro', 'mm', 1, 1), (6, 2, 'Espesor', 'mm', 1, 2), (7, 2, 'Longitud', 'm', 0, 3),
 (8, 3, 'Alas', 'mm', 1, 1), (9, 3, 'Espesor', 'mm', 1, 2), (10, 3, 'Longitud', 'm', 0, 3),
 (11, 4, 'Ancho', 'mm', 1, 1), (12, 4, 'Espesor', 'mm', 1, 2), (13, 4, 'Longitud', 'm', 0, 3),
 (14, 5, 'Largo', 'mm', 1, 1), (15, 5, 'Ancho', 'mm', 1, 2), (16, 5, 'Espesor', 'mm', 1, 3),
 (17, 6, 'Altura', 'mm', 1, 1), (18, 6, 'Alas', 'mm', 1, 2), (19, 6, 'Espesor', 'mm', 1, 3),
 (20, 7, 'Altura', 'mm', 1, 1), (21, 7, 'Ancho', 'mm', 1, 2), (22, 7, 'Peso', 'kg/m', 1, 3),
 (23, 8, 'Diámetro', 'mm', 1, 1),
 (24, 9, 'Diámetro', 'mm', 1, 1), (25, 9, 'Espesor', 'mm', 1, 2);

-- Stock en UNIDAD BASE: los tubos en metros (40 barras de 6 m = 240 m), electrodos en kg.
INSERT INTO productos (id_producto, codigo, nombre, descripcion, id_categoria, material, norma, unidad_base,
                       precio_base, stock, stock_minimo, peso_kg, destacado) VALUES
 (1,  'TC-25-15',    'Tubo cuadrado 1" x 1" x 1.5 mm', 'Tubo de acero LAC para estructuras ligeras, puertas y rejas.', 1, 'Acero LAC', 'ASTM A500', 'metro', 5.50, 240, 36, 1.110, 1),
 (2,  'TR-40-20-15', 'Tubo rectangular 40 x 20 x 1.5 mm', 'Tubo rectangular de acero LAC.', 1, 'Acero LAC', 'ASTM A500', 'metro', 6.80, 180, 30, 1.340, 0),
 (3,  'TRD-1-2',     'Tubo redondo 1" x 2 mm', 'Tubo redondo para barandas y estructuras.', 2, 'Acero LAC', 'ASTM A53', 'metro', 6.20, 120, 24, 1.150, 1),
 (4,  'ANG-1-18',    'Ángulo 1" x 1" x 1/8"', 'Ángulo de alas iguales de acero estructural.', 3, 'Acero A36', 'ASTM A36', 'metro', 4.90, 300, 60, 1.190, 0),
 (5,  'PLT-1-18',    'Platina 1" x 1/8"', 'Platina de acero para refuerzos y herrería.', 4, 'Acero A36', 'ASTM A36', 'metro', 3.20, 6, 30, 0.640, 0),
 (6,  'PLA-LAF-15',  'Plancha LAF 1.5 mm 1.20 x 2.40 m', 'Plancha laminada en frío.', 5, 'Acero LAF', 'ASTM A1008', 'plancha', 165.00, 25, 5, 33.900, 1),
 (7,  'PLA-GAL-05',  'Plancha galvanizada 0.5 mm 1.20 x 2.40 m', 'Plancha galvanizada para coberturas y ductos.', 5, 'Acero galvanizado', 'ASTM A653', 'plancha', 89.90, 0, 5, 11.300, 0),
 (8,  'CU-3-316',    'Canal U 3" x 1 1/2" x 3/16"', 'Canal U estructural para techos y estructuras.', 6, 'Acero A36', 'ASTM A36', 'metro', 18.50, 60, 12, 6.100, 1),
 (9,  'VH-W6X15',    'Viga H W6 x 15 lb/pie', 'Viga de ala ancha para estructuras pesadas.', 7, 'Acero A572', 'ASTM A572 Gr50', 'metro', 95.00, 36, 6, 22.300, 0),
 (10, 'ELE-6011-18', 'Electrodo E6011 1/8"', 'Electrodo celulósico para soldadura en toda posición.', 8, 'Acero al carbono', 'AWS A5.1', 'kg', 16.50, 80, 20, 1.000, 1),
 (11, 'DIS-412-1',   'Disco de corte 4 1/2" x 1 mm', 'Disco abrasivo extrafino para metal.', 9, 'Óxido de aluminio', 'EN 12413', 'unidad', 4.50, 200, 50, 0.040, 1);

INSERT INTO producto_atributos (id_producto, id_atributo, valor) VALUES
 (1, 1, 25.4), (1, 2, 25.4), (1, 3, 1.5), (1, 4, 6),
 (2, 1, 40),   (2, 2, 20),   (2, 3, 1.5), (2, 4, 6),
 (3, 5, 25.4), (3, 6, 2),    (3, 7, 6),
 (4, 8, 25.4), (4, 9, 3.2),  (4, 10, 6),
 (5, 11, 25.4), (5, 12, 3.2), (5, 13, 6),
 (6, 14, 2400), (6, 15, 1200), (6, 16, 1.5),
 (7, 14, 2400), (7, 15, 1200), (7, 16, 0.5),
 (8, 17, 76.2), (8, 18, 38.1), (8, 19, 4.8),
 (9, 20, 152),  (9, 21, 152),  (9, 22, 22.3),
 (10, 23, 3.2),
 (11, 24, 115), (11, 25, 1);

-- precio NULL = precio_base x factor. Con valor = precio especial (p. ej. la barra completa sale más barata).
INSERT INTO presentaciones (id_presentacion, id_producto, nombre, factor, precio, es_predeterminada) VALUES
 (1,  1,  'Barra de 6 m', 6, 31.00, 1),  (2,  1,  'Metro', 1, NULL, 0),
 (3,  2,  'Barra de 6 m', 6, 39.00, 1),  (4,  2,  'Metro', 1, NULL, 0),
 (5,  3,  'Barra de 6 m', 6, 35.50, 1),  (6,  3,  'Metro', 1, NULL, 0),
 (7,  4,  'Barra de 6 m', 6, 28.00, 1),  (8,  4,  'Metro', 1, NULL, 0),
 (9,  5,  'Barra de 6 m', 6, 18.50, 1),  (10, 5,  'Metro', 1, NULL, 0),
 (11, 6,  'Plancha', 1, NULL, 1),
 (12, 7,  'Plancha', 1, NULL, 1),
 (13, 8,  'Barra de 6 m', 6, 108.00, 1), (14, 8,  'Metro', 1, NULL, 0),
 (15, 9,  'Barra de 6 m', 6, NULL, 1),   (16, 9,  'Metro', 1, NULL, 0),
 (17, 10, 'Kilogramo', 1, NULL, 1),      (18, 10, 'Caja x 20 kg', 20, 310.00, 0),
 (19, 11, 'Unidad', 1, NULL, 1),         (20, 11, 'Caja x 25 unidades', 25, 100.00, 0);
