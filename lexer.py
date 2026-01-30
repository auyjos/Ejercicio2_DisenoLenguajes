"""
Analizador Léxico (Tokenizador) para código Java
Implementación sin autómatas ni expresiones regulares
Diseño de Lenguajes - Enero 2026
"""

# ============================================================================
# DEFINICIÓN DE TIPOS DE TOKENS
# ============================================================================

class TokenType:
    # Palabras reservadas
    KEYWORD = "KEYWORD"
    
    # Identificadores y literales
    IDENTIFIER = "IDENTIFIER"
    INTEGER_LITERAL = "INTEGER_LITERAL"
    DOUBLE_LITERAL = "DOUBLE_LITERAL"
    STRING_LITERAL = "STRING_LITERAL"
    CHAR_LITERAL = "CHAR_LITERAL"
    
    # Operadores
    OPERATOR = "OPERATOR"
    
    # Delimitadores
    DELIMITER = "DELIMITER"
    
    # Comentarios
    SINGLE_LINE_COMMENT = "SINGLE_LINE_COMMENT"
    MULTI_LINE_COMMENT = "MULTI_LINE_COMMENT"
    
    # Fin de archivo
    EOF = "EOF"
    
    # Error
    ERROR = "ERROR"


# ============================================================================
# CLASE TOKEN
# ============================================================================

class Token:
    def __init__(self, token_type, lexeme, line, column):
        self.type = token_type
        self.lexeme = lexeme
        self.line = line
        self.column = column
    
    def __str__(self):
        return f"Token({self.type}, '{self.lexeme}', línea:{self.line}, col:{self.column})"
    
    def __repr__(self):
        return self.__str__()


# ============================================================================
# TABLA DE SÍMBOLOS
# ============================================================================

class SymbolTable:
    def __init__(self):
        self.symbols = {}
        self.next_id = 1
    
    def add(self, name, token_info):
        """Agrega un identificador a la tabla de símbolos"""
        if name not in self.symbols:
            self.symbols[name] = {
                'id': self.next_id,
                'name': name,
                'occurrences': [],
                'first_occurrence': token_info
            }
            self.next_id += 1
        
        # Registrar cada ocurrencia
        self.symbols[name]['occurrences'].append({
            'line': token_info['line'],
            'column': token_info['column']
        })
    
    def lookup(self, name):
        """Busca un identificador en la tabla"""
        return self.symbols.get(name, None)
    
    def display(self):
        """Muestra el contenido de la tabla de símbolos"""
        print("\n" + "=" * 70)
        print("TABLA DE SÍMBOLOS")
        print("=" * 70)
        print(f"{'ID':<5} {'Nombre':<25} {'Primera aparición':<20} {'Ocurrencias':<10}")
        print("-" * 70)
        
        for name, info in sorted(self.symbols.items(), key=lambda x: x[1]['id']):
            first = f"línea {info['first_occurrence']['line']}, col {info['first_occurrence']['column']}"
            count = len(info['occurrences'])
            print(f"{info['id']:<5} {name:<25} {first:<20} {count}")
        
        print("=" * 70)
        print(f"Total de identificadores únicos: {len(self.symbols)}")


# ============================================================================
# ANALIZADOR LÉXICO (LEXER/SCANNER)
# ============================================================================

class Lexer:
    # Palabras reservadas de Java
    KEYWORDS = {
        'abstract', 'assert', 'boolean', 'break', 'byte', 'case', 'catch',
        'char', 'class', 'const', 'continue', 'default', 'do', 'double',
        'else', 'enum', 'extends', 'final', 'finally', 'float', 'for',
        'goto', 'if', 'implements', 'import', 'instanceof', 'int', 'interface',
        'long', 'native', 'new', 'package', 'private', 'protected', 'public',
        'return', 'short', 'static', 'strictfp', 'super', 'switch',
        'synchronized', 'this', 'throw', 'throws', 'transient', 'try',
        'void', 'volatile', 'while', 'true', 'false', 'null', 'String'
    }
    
    # Operadores (ordenados de mayor a menor longitud para matching correcto)
    OPERATORS = [
        '>>>=', '>>=', '<<=',  # Operadores de asignación de 4 caracteres
        '>>>', '++', '--', '==', '!=', '>=', '<=', '&&', '||',  # 2-3 caracteres
        '+=', '-=', '*=', '/=', '%=', '&=', '|=', '^=', '>>', '<<',
        '+', '-', '*', '/', '%', '&', '|', '^', '~', '!', '<', '>', '=', '?', ':'
    ]
    
    # Delimitadores
    DELIMITERS = {
        '(': 'LPAREN',
        ')': 'RPAREN',
        '{': 'LBRACE',
        '}': 'RBRACE',
        '[': 'LBRACKET',
        ']': 'RBRACKET',
        ';': 'SEMICOLON',
        ',': 'COMMA',
        '.': 'DOT'
    }
    
    def __init__(self, source_code):
        self.source = source_code
        self.pos = 0  # Posición actual en el código fuente
        self.line = 1  # Línea actual
        self.column = 1  # Columna actual
        self.tokens = []  # Lista de tokens encontrados
        self.symbol_table = SymbolTable()
    
    def current_char(self):
        """Retorna el carácter actual o None si llegamos al final"""
        if self.pos < len(self.source):
            return self.source[self.pos]
        return None
    
    def peek(self, offset=1):
        """Mira el carácter en posición actual + offset sin avanzar"""
        peek_pos = self.pos + offset
        if peek_pos < len(self.source):
            return self.source[peek_pos]
        return None
    
    def advance(self):
        """Avanza una posición y actualiza línea/columna"""
        if self.current_char() == '\n':
            self.line += 1
            self.column = 1
        else:
            self.column += 1
        self.pos += 1
    
    def skip_whitespace(self):
        """Salta espacios en blanco, tabs y saltos de línea"""
        while self.current_char() is not None and self.current_char() in ' \t\n\r':
            self.advance()
    
    def is_letter(self, char):
        """Verifica si un carácter es una letra (incluyendo _)"""
        if char is None:
            return False
        # Verificación manual sin regex
        return (('a' <= char <= 'z') or 
                ('A' <= char <= 'Z') or 
                char == '_')
    
    def is_digit(self, char):
        """Verifica si un carácter es un dígito"""
        if char is None:
            return False
        return '0' <= char <= '9'
    
    def is_alphanumeric(self, char):
        """Verifica si es letra, dígito o _"""
        return self.is_letter(char) or self.is_digit(char)
    
    def read_identifier_or_keyword(self):
        """Lee un identificador o palabra reservada"""
        start_line = self.line
        start_column = self.column
        lexeme = ""
        
        # Un identificador comienza con letra o _
        while self.current_char() is not None and self.is_alphanumeric(self.current_char()):
            lexeme += self.current_char()
            self.advance()
        
        # Determinar si es palabra reservada o identificador
        if lexeme in self.KEYWORDS:
            return Token(TokenType.KEYWORD, lexeme, start_line, start_column)
        else:
            # Agregar a tabla de símbolos
            self.symbol_table.add(lexeme, {'line': start_line, 'column': start_column})
            return Token(TokenType.IDENTIFIER, lexeme, start_line, start_column)
    
    def read_number(self):
        """Lee un número (entero o decimal)"""
        start_line = self.line
        start_column = self.column
        lexeme = ""
        is_double = False
        
        # Leer parte entera
        while self.current_char() is not None and self.is_digit(self.current_char()):
            lexeme += self.current_char()
            self.advance()
        
        # Verificar si hay punto decimal
        if self.current_char() == '.' and self.is_digit(self.peek()):
            is_double = True
            lexeme += self.current_char()
            self.advance()
            
            # Leer parte decimal
            while self.current_char() is not None and self.is_digit(self.current_char()):
                lexeme += self.current_char()
                self.advance()
        
        # Verificar sufijo de tipo (f, F, d, D, l, L)
        if self.current_char() in 'fFdDlL':
            if self.current_char() in 'fFdD':
                is_double = True
            lexeme += self.current_char()
            self.advance()
        
        token_type = TokenType.DOUBLE_LITERAL if is_double else TokenType.INTEGER_LITERAL
        return Token(token_type, lexeme, start_line, start_column)
    
    def read_string(self):
        """Lee un string literal (entre comillas dobles)"""
        start_line = self.line
        start_column = self.column
        lexeme = "\""
        self.advance()  # Saltar comilla inicial
        
        while self.current_char() is not None and self.current_char() != '"':
            # Manejar secuencias de escape
            if self.current_char() == '\\':
                lexeme += self.current_char()
                self.advance()
                if self.current_char() is not None:
                    lexeme += self.current_char()
                    self.advance()
            else:
                lexeme += self.current_char()
                self.advance()
        
        if self.current_char() == '"':
            lexeme += "\""
            self.advance()
            return Token(TokenType.STRING_LITERAL, lexeme, start_line, start_column)
        else:
            return Token(TokenType.ERROR, lexeme, start_line, start_column)
    
    def read_char(self):
        """Lee un carácter literal (entre comillas simples)"""
        start_line = self.line
        start_column = self.column
        lexeme = "'"
        self.advance()  # Saltar comilla inicial
        
        # Manejar secuencia de escape o carácter normal
        if self.current_char() == '\\':
            lexeme += self.current_char()
            self.advance()
            if self.current_char() is not None:
                lexeme += self.current_char()
                self.advance()
        elif self.current_char() is not None and self.current_char() != "'":
            lexeme += self.current_char()
            self.advance()
        
        if self.current_char() == "'":
            lexeme += "'"
            self.advance()
            return Token(TokenType.CHAR_LITERAL, lexeme, start_line, start_column)
        else:
            return Token(TokenType.ERROR, lexeme, start_line, start_column)
    
    def read_single_line_comment(self):
        """Lee un comentario de una línea (//)"""
        start_line = self.line
        start_column = self.column
        lexeme = "//"
        self.advance()  # Saltar primer /
        self.advance()  # Saltar segundo /
        
        while self.current_char() is not None and self.current_char() != '\n':
            lexeme += self.current_char()
            self.advance()
        
        return Token(TokenType.SINGLE_LINE_COMMENT, lexeme, start_line, start_column)
    
    def read_multi_line_comment(self):
        """Lee un comentario multilínea (/* ... */)"""
        start_line = self.line
        start_column = self.column
        lexeme = "/*"
        self.advance()  # Saltar /
        self.advance()  # Saltar *
        
        while self.current_char() is not None:
            if self.current_char() == '*' and self.peek() == '/':
                lexeme += "*/"
                self.advance()
                self.advance()
                break
            lexeme += self.current_char()
            self.advance()
        
        return Token(TokenType.MULTI_LINE_COMMENT, lexeme, start_line, start_column)
    
    def read_operator(self):
        """Lee un operador"""
        start_line = self.line
        start_column = self.column
        
        # Intentar hacer match con operadores más largos primero
        for op in self.OPERATORS:
            match = True
            for i, char in enumerate(op):
                if self.peek(i) != char if i > 0 else self.current_char() != char:
                    match = False
                    break
            
            if match:
                # Verificar que hemos encontrado el operador correcto
                test_str = ""
                for i in range(len(op)):
                    if i == 0:
                        test_str += self.current_char() if self.current_char() else ""
                    else:
                        test_str += self.peek(i) if self.peek(i) else ""
                
                if test_str == op:
                    for _ in range(len(op)):
                        self.advance()
                    return Token(TokenType.OPERATOR, op, start_line, start_column)
        
        # Si no encontramos operador conocido
        char = self.current_char()
        self.advance()
        return Token(TokenType.ERROR, char, start_line, start_column)
    
    def tokenize(self):
        """Proceso principal de tokenización"""
        while self.current_char() is not None:
            # Saltar espacios en blanco
            if self.current_char() in ' \t\n\r':
                self.skip_whitespace()
                continue
            
            start_line = self.line
            start_column = self.column
            char = self.current_char()
            
            # Comentarios
            if char == '/' and self.peek() == '/':
                token = self.read_single_line_comment()
                self.tokens.append(token)
                continue
            
            if char == '/' and self.peek() == '*':
                token = self.read_multi_line_comment()
                self.tokens.append(token)
                continue
            
            # Identificadores y palabras reservadas
            if self.is_letter(char):
                token = self.read_identifier_or_keyword()
                self.tokens.append(token)
                continue
            
            # Números
            if self.is_digit(char):
                token = self.read_number()
                self.tokens.append(token)
                continue
            
            # Strings
            if char == '"':
                token = self.read_string()
                self.tokens.append(token)
                continue
            
            # Caracteres
            if char == "'":
                token = self.read_char()
                self.tokens.append(token)
                continue
            
            # Delimitadores
            if char in self.DELIMITERS:
                token = Token(TokenType.DELIMITER, char, start_line, start_column)
                self.tokens.append(token)
                self.advance()
                continue
            
            # Operadores (incluyendo /)
            if char in '+-*/%&|^~!=<>?:' or char == '/':
                token = self.read_operator()
                self.tokens.append(token)
                continue
            
            # Carácter no reconocido
            token = Token(TokenType.ERROR, char, start_line, start_column)
            self.tokens.append(token)
            self.advance()
        
        # Agregar token de fin de archivo
        self.tokens.append(Token(TokenType.EOF, "EOF", self.line, self.column))
        
        return self.tokens
    
    def display_tokens(self):
        """Muestra todos los tokens encontrados"""
        print("\n" + "=" * 90)
        print("LISTA DE TOKENS")
        print("=" * 90)
        print(f"{'#':<5} {'Tipo':<25} {'Lexema':<35} {'Línea':<8} {'Columna':<8}")
        print("-" * 90)
        
        for i, token in enumerate(self.tokens, 1):
            lexeme_display = token.lexeme[:32] + "..." if len(token.lexeme) > 35 else token.lexeme
            lexeme_display = lexeme_display.replace('\n', '\\n')
            print(f"{i:<5} {token.type:<25} {lexeme_display:<35} {token.line:<8} {token.column:<8}")
        
        print("=" * 90)
        print(f"Total de tokens: {len(self.tokens)}")


# ============================================================================
# CÓDIGO FUENTE A ANALIZAR
# ============================================================================

SOURCE_CODE = '''public class PotionBrewer {
    // Ingredient costs in gold coins
    private static final double HERB_PRICE = 5.50;
    private static final int MUSHROOM_PRICE = 3;
    private String brewerName;
    private double goldCoins;
    private int potionsBrewed;

    public PotionBrewer(String name, double startingGold) {
        this.brewerName = name;
        this.goldCoins = startingGold;
        this.potionsBrewed = 0;
    }

    public static void main(String[] args) {
        PotionBrewer wizard = new PotionBrewer("Gandalf, the Wise", 100.0);
        String[] ingredients = {"Mandrake Root", "Dragon Scale", "Phoenix Feather"};

        wizard.brewHealthPotion(3, 2); // 3 herbs, 2 mushrooms
        wizard.brewHealthPotion(5, 4);

        wizard.printStatus();
    }

    /* Brews a potion if we have enough gold */
    public void brewHealthPotion(int herbCount, int mushroomCount) {
        double totalCost = (herbCount * HERB_PRICE) + (mushroomCount * MUSHROOM_PRICE);
        if (totalCost <= this.goldCoins) {
            this.goldCoins -= totalCost; // Deduct the cost
            this.potionsBrewed++;
            System.out.println("Success! Potion brewed for " + totalCost + " gold.");
        } else {
            System.out.println("Not enough gold! Need: " + totalCost);
        }
    }

    // Prints the current brewer status
    public void printStatus() {
        System.out.println("\\n=== Brewer Status ===");
        System.out.println("Name: " + this.brewerName);
        System.out.println("Gold remaining: " + this.goldCoins);
        System.out.println("Potions brewed: " + this.potionsBrewed);
    }
}'''


# ============================================================================
# FUNCIÓN PRINCIPAL
# ============================================================================

def main():
    print("=" * 90)
    print("ANALIZADOR LÉXICO PARA JAVA")
    print("Implementación sin autómatas ni expresiones regulares")
    print("=" * 90)
    
    # Crear el lexer y tokenizar
    lexer = Lexer(SOURCE_CODE)
    tokens = lexer.tokenize()
    
    # Mostrar resultados
    lexer.display_tokens()
    lexer.symbol_table.display()
    
    # Estadísticas
    print("\n" + "=" * 70)
    print("ESTADÍSTICAS")
    print("=" * 70)
    
    stats = {}
    for token in tokens:
        stats[token.type] = stats.get(token.type, 0) + 1
    
    for token_type, count in sorted(stats.items()):
        print(f"  {token_type}: {count}")


if __name__ == "__main__":
    main()
