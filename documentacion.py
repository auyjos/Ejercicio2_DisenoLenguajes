# ============================================================================
# DOCUMENTACIÓN DEL ANALIZADOR LÉXICO
# ============================================================================

"""
================================================================================
                    EXPLICACIÓN DETALLADA DEL SCANNER
================================================================================

1. CÓMO FUNCIONA EL SCANNER
================================================================================

El analizador léxico (scanner/lexer) implementado funciona mediante un proceso
de ANÁLISIS CARÁCTER POR CARÁCTER sin usar autómatas formales ni expresiones
regulares. La técnica utilizada se conoce como "lexer ad-hoc" o "hand-written
lexer".

PROCESO DE TOKENIZACIÓN:
------------------------

1.1 INICIALIZACIÓN:
    - Se carga el código fuente completo en memoria como una cadena.
    - Se inicializan tres punteros de control:
        * pos: posición actual en el código fuente (índice del carácter)
        * line: número de línea actual (para reportar errores)
        * column: columna actual en la línea

1.2 CICLO PRINCIPAL:
    El scanner opera en un bucle while que continúa hasta procesar todo el código:
    
    while posición_actual < longitud_del_código:
        1. Saltar espacios en blanco (whitespace skipper)
        2. Examinar el carácter actual
        3. Decidir qué tipo de token puede comenzar con ese carácter
        4. Llamar al método específico para leer ese tipo de token
        5. Agregar el token a la lista de tokens
        6. Avanzar al siguiente carácter no procesado

1.3 DECISIÓN DE TIPO DE TOKEN:
    Se usa una serie de condiciones if-elif basadas en el carácter actual:
    
    - Si es '/' y el siguiente es '/': → Comentario de una línea
    - Si es '/' y el siguiente es '*': → Comentario multilínea
    - Si es letra o '_': → Identificador o palabra reservada
    - Si es dígito: → Número (entero o decimal)
    - Si es '"': → String literal
    - Si es "'": → Carácter literal
    - Si está en DELIMITADORES: → Delimitador
    - Si es operador: → Operador
    - Otro caso: → Error

1.4 LECTURA DE TOKENS ESPECÍFICOS:
    
    a) IDENTIFICADORES/KEYWORDS:
       - Se leen todos los caracteres consecutivos que sean alfanuméricos
       - Se verifica si el lexema está en la lista de palabras reservadas
       - Si es palabra reservada → Token KEYWORD
       - Si no → Token IDENTIFIER + agregar a tabla de símbolos
    
    b) NÚMEROS:
       - Se leen todos los dígitos consecutivos (parte entera)
       - Si hay un '.' seguido de dígito → leer parte decimal
       - Se verifica sufijo de tipo (f, F, d, D, l, L)
       - Se determina si es INTEGER_LITERAL o DOUBLE_LITERAL
    
    c) STRINGS:
       - Se salta la comilla inicial
       - Se leen caracteres hasta encontrar otra comilla
       - Se manejan secuencias de escape (\\n, \\t, etc.)
    
    d) COMENTARIOS:
       - Línea simple: leer hasta encontrar '\\n'
       - Multilínea: leer hasta encontrar '*/'

1.5 LOOKAHEAD:
    El scanner implementa "lookahead" de 1 carácter mediante el método peek()
    que permite ver el siguiente carácter sin avanzar la posición. Esto es
    esencial para:
    - Distinguir '/' de '//' y '/*'
    - Distinguir '=' de '=='
    - Verificar si un '.' es decimal o separador

================================================================================

2. ESTRUCTURA DE DATOS
================================================================================

TABLA DE SÍMBOLOS:
------------------
La tabla de símbolos es un diccionario (hash table) que almacena:
- Nombre del identificador (clave)
- ID único asignado
- Primera aparición (línea y columna)
- Lista de todas las ocurrencias

Esto permite:
- Búsqueda en O(1) para verificar si un símbolo ya existe
- Registro de múltiples usos del mismo identificador
- Facilita análisis posteriores (semántico, verificación de declaraciones)

================================================================================

3. MODIFICACIONES PARA RECUPERACIÓN DE ERRORES
================================================================================

Para implementar recuperación de errores (error recovery), se necesitarían las
siguientes modificaciones:

3.1 MODO PÁNICO (PANIC MODE):
    - Cuando se encuentra un error, saltar caracteres hasta encontrar un
      "punto de sincronización" (;, }, etc.)
    - Implementación:
    
    def panic_mode_recovery(self):
        sync_chars = {';', '}', '{', '\\n'}
        while self.current_char() is not None:
            if self.current_char() in sync_chars:
                break
            self.advance()

3.2 INSERCIÓN/ELIMINACIÓN DE TOKENS:
    - Si falta un carácter esperado (ej: comilla de cierre), insertarlo
    - Si hay un carácter inválido, eliminarlo y continuar
    
    def recover_from_unclosed_string(self):
        # Insertar comilla de cierre ficticia
        self.report_error("String no cerrado, insertando comilla")
        return Token(TokenType.STRING_LITERAL, lexeme + '"', ...)

3.3 LISTA DE ERRORES:
    - En lugar de detener el análisis, agregar errores a una lista:
    
    class Lexer:
        def __init__(self):
            self.errors = []
        
        def report_error(self, message, line, column):
            self.errors.append({
                'message': message,
                'line': line,
                'column': column
            })

3.4 TOKENS DE ERROR CONTINUABLES:
    - Crear tokens de error que permitan continuar:
    
    if self.current_char() == '@':  # Carácter inválido en Java (fuera de anotaciones)
        self.report_error("Carácter no reconocido")
        self.advance()  # Saltar y continuar
        continue

3.5 MÁXIMO DE ERRORES:
    - Establecer un límite de errores antes de abortar:
    
    MAX_ERRORS = 100
    if len(self.errors) >= MAX_ERRORS:
        raise TooManyErrorsException("Demasiados errores léxicos")

================================================================================

4. MODIFICACIONES PARA IDIOMAS SIN ESPACIOS (EJ: JAPONÉS)
================================================================================

Los idiomas como el japonés, chino o tailandés no utilizan espacios entre
palabras, lo que presenta desafíos únicos para el análisis léxico.

4.1 PROBLEMA PRINCIPAL:
    En español/inglés: "hola mundo" → ["hola", "mundo"]
    En japonés: "こんにちは世界" → ¿["こんにちは", "世界"]?
    
    Sin espacios, el lexer no puede saber dónde termina una palabra.

4.2 SOLUCIONES NECESARIAS:

    a) DICCIONARIO DE PALABRAS:
       - Mantener un diccionario de todas las palabras/tokens válidos
       - Usar coincidencia de máxima longitud (Maximum Matching):
       
       def tokenize_japanese(self, text):
           tokens = []
           pos = 0
           while pos < len(text):
               # Intentar con la subcadena más larga primero
               for length in range(MAX_TOKEN_LENGTH, 0, -1):
                   substring = text[pos:pos+length]
                   if substring in self.dictionary:
                       tokens.append(substring)
                       pos += length
                       break

    b) SEGMENTACIÓN MORFOLÓGICA:
       - Usar bibliotecas especializadas como MeCab (japonés) o Jieba (chino)
       - Estas usan modelos estadísticos y diccionarios
       
       import MeCab
       mecab = MeCab.Tagger()
       result = mecab.parse("こんにちは世界")

    c) CATEGORIZACIÓN DE CARACTERES:
       - Japonés mezcla varios sistemas de escritura:
         * Hiragana (あいう): partículas, terminaciones verbales
         * Katakana (アイウ): préstamos extranjeros
         * Kanji (漢字): sustantivos, raíces verbales
       
       - Cambios entre sistemas pueden indicar límites de tokens:
       
       def is_hiragana(char):
           return 0x3040 <= ord(char) <= 0x309F
       
       def is_katakana(char):
           return 0x30A0 <= ord(char) <= 0x30FF
       
       def is_kanji(char):
           return 0x4E00 <= ord(char) <= 0x9FFF

    d) TOKENIZACIÓN BASADA EN CARACTERES:
       - Para algunos lenguajes de programación, cada carácter es un token
       - Simplifica el lexer pero complica el parser
       
    e) MACHINE LEARNING:
       - Entrenar modelos de segmentación con corpus anotados
       - Redes neuronales LSTM/Transformer para predicción de límites

4.3 EJEMPLO DE IMPLEMENTACIÓN:

    class JapaneseLexer:
        def __init__(self):
            self.dictionary = self.load_dictionary()
        
        def tokenize(self, text):
            tokens = []
            pos = 0
            
            while pos < len(text):
                # Saltar puntuación y espacios Unicode
                if self.is_punctuation(text[pos]):
                    tokens.append(Token(PUNCTUATION, text[pos]))
                    pos += 1
                    continue
                
                # Buscar el token más largo que coincida
                best_match = None
                best_length = 0
                
                for length in range(min(20, len(text)-pos), 0, -1):
                    candidate = text[pos:pos+length]
                    if candidate in self.dictionary:
                        best_match = candidate
                        best_length = length
                        break
                
                if best_match:
                    tokens.append(Token(WORD, best_match))
                    pos += best_length
                else:
                    # Carácter desconocido - tratar como token individual
                    tokens.append(Token(UNKNOWN, text[pos]))
                    pos += 1
            
            return tokens

4.4 CONSIDERACIONES ADICIONALES:
    - El lexer necesitaría soporte Unicode completo
    - La tabla de símbolos debería manejar identificadores en múltiples scripts
    - Los comentarios y strings podrían contener cualquier carácter Unicode
    - Las palabras reservadas seguirían siendo ASCII en la mayoría de lenguajes

================================================================================

5. COMPLEJIDAD ALGORÍTMICA
================================================================================

- Tokenización: O(n) donde n es la longitud del código fuente
- Búsqueda en tabla de símbolos: O(1) amortizado (hash table)
- Verificación de palabra reservada: O(k) donde k es la longitud de la palabra
- Espacio: O(n + m) donde m es el número de tokens únicos

================================================================================
"""

# Este archivo es solo documentación - no hay código ejecutable
