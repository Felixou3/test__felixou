#include <ctype.h>
#include <stdbool.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

#ifdef _WIN32
#include <windows.h>
#endif

#include "runtime_embedded.h"

#define MAX_TOKENS 200000
#define MAX_ITEMS 256
#define MAX_NAME 128

typedef enum {
    TOKEN_IDENTIFIER,
    TOKEN_NUMBER,
    TOKEN_STRING,
    TOKEN_SYMBOL,
    TOKEN_EOF
} TokenKind;

typedef struct {
    TokenKind kind;
    const char *start;
    size_t length;
    int line;
    int column;
} Token;

typedef struct {
    int kind;
    int start;
    int open_brace;
    int close_brace;
    int end;
    char name[MAX_NAME];
} Item;

typedef struct {
    const char *source;
    size_t length;
    size_t position;
    int line;
    int column;
    Token *tokens;
    int count;
} Lexer;

static void fatal(const char *message) {
    fprintf(stderr, "silex_compiler: %s\n", message);
    exit(1);
}

static void *allocate(size_t count, size_t size) {
    void *memory = calloc(count, size);
    if (memory == NULL) {
        fatal("out of memory");
    }
    return memory;
}

static char *read_source(const char *path) {
    FILE *file = fopen(path, "rb");
    if (file == NULL) {
        fprintf(stderr, "silex_compiler: cannot open %s\n", path);
        exit(1);
    }
    if (fseek(file, 0, SEEK_END) != 0) {
        fclose(file);
        fatal("cannot seek input file");
    }
    long size = ftell(file);
    if (size < 0) {
        fclose(file);
        fatal("cannot determine input size");
    }
    if (fseek(file, 0, SEEK_SET) != 0) {
        fclose(file);
        fatal("cannot seek input file");
    }
    char *source = allocate((size_t)size + 1, 1);
    size_t read_count = fread(source, 1, (size_t)size, file);
    if (read_count != (size_t)size) {
        fclose(file);
        free(source);
        fatal("cannot read input file");
    }
    source[size] = '\0';
    fclose(file);
    return source;
}

static void advance(Lexer *lexer, size_t count) {
    size_t index;
    for (index = 0; index < count; index++) {
        if (lexer->source[lexer->position] == '\n') {
            lexer->line++;
            lexer->column = 1;
        } else {
            lexer->column++;
        }
        lexer->position++;
    }
}

static bool starts_with(const Lexer *lexer, const char *text) {
    size_t length = strlen(text);
    return lexer->position + length <= lexer->length &&
           strncmp(lexer->source + lexer->position, text, length) == 0;
}

static void skip_space_and_comments(Lexer *lexer) {
    while (lexer->position < lexer->length) {
        char current = lexer->source[lexer->position];
        if (isspace((unsigned char)current)) {
            advance(lexer, 1);
            continue;
        }
        if (starts_with(lexer, "//")) {
            while (lexer->position < lexer->length && lexer->source[lexer->position] != '\n') {
                advance(lexer, 1);
            }
            continue;
        }
        if (starts_with(lexer, "/*")) {
            advance(lexer, 2);
            while (lexer->position < lexer->length && !starts_with(lexer, "*/")) {
                advance(lexer, 1);
            }
            if (lexer->position >= lexer->length) {
                fatal("unterminated block comment");
            }
            advance(lexer, 2);
            continue;
        }
        return;
    }
}

static void add_token(Lexer *lexer, TokenKind kind, size_t start, int line, int column) {
    if (lexer->count >= MAX_TOKENS) {
        fatal("too many tokens");
    }
    Token *token = &lexer->tokens[lexer->count++];
    token->kind = kind;
    token->start = lexer->source + start;
    token->length = lexer->position - start;
    token->line = line;
    token->column = column;
}

static void read_string(Lexer *lexer) {
    size_t start = lexer->position;
    int line = lexer->line;
    int column = lexer->column;
    advance(lexer, 1);
    while (lexer->position < lexer->length) {
        char current = lexer->source[lexer->position];
        if (current == '\\') {
            advance(lexer, 1);
            if (lexer->position >= lexer->length) {
                break;
            }
            advance(lexer, 1);
            continue;
        }
        if (current == '"') {
            advance(lexer, 1);
            add_token(lexer, TOKEN_STRING, start, line, column);
            return;
        }
        if (current == '\n') {
            break;
        }
        advance(lexer, 1);
    }
    fprintf(stderr, "silex_compiler: %d:%d: unterminated string literal\n", line, column);
    exit(1);
}

static void tokenize(Lexer *lexer) {
    static const char *one_character = "+-*/%=<>!(){}[];,.";
    while (true) {
        skip_space_and_comments(lexer);
        if (lexer->position >= lexer->length) {
            add_token(lexer, TOKEN_EOF, lexer->position, lexer->line, lexer->column);
            return;
        }
        size_t start = lexer->position;
        int line = lexer->line;
        int column = lexer->column;
        char current = lexer->source[lexer->position];
        if (current == '"') {
            read_string(lexer);
            continue;
        }
        if (isdigit((unsigned char)current) ||
            (current == '.' && lexer->position + 1 < lexer->length &&
             isdigit((unsigned char)lexer->source[lexer->position + 1]))) {
            bool exponent = false;
            while (lexer->position < lexer->length) {
                char digit = lexer->source[lexer->position];
                if (isdigit((unsigned char)digit) || digit == '.') {
                    advance(lexer, 1);
                    continue;
                }
                if ((digit == 'e' || digit == 'E') && !exponent) {
                    exponent = true;
                    advance(lexer, 1);
                    if (lexer->position < lexer->length &&
                        (lexer->source[lexer->position] == '+' || lexer->source[lexer->position] == '-')) {
                        advance(lexer, 1);
                    }
                    continue;
                }
                break;
            }
            add_token(lexer, TOKEN_NUMBER, start, line, column);
            continue;
        }
        if (isalpha((unsigned char)current) || current == '_') {
            advance(lexer, 1);
            while (lexer->position < lexer->length) {
                char identifier = lexer->source[lexer->position];
                if (!isalnum((unsigned char)identifier) && identifier != '_') {
                    break;
                }
                advance(lexer, 1);
            }
            add_token(lexer, TOKEN_IDENTIFIER, start, line, column);
            continue;
        }
        if (starts_with(lexer, "==") || starts_with(lexer, "!=") ||
            starts_with(lexer, "<=") || starts_with(lexer, ">=") ||
            starts_with(lexer, "&&") || starts_with(lexer, "||")) {
            advance(lexer, 2);
            add_token(lexer, TOKEN_SYMBOL, start, line, column);
            continue;
        }
        if (strchr(one_character, current) != NULL) {
            advance(lexer, 1);
            add_token(lexer, TOKEN_SYMBOL, start, line, column);
            continue;
        }
        fprintf(stderr, "silex_compiler: %d:%d: unexpected character '%c'\n", line, column, current);
        exit(1);
    }
}

static bool token_is(const Token *token, const char *text) {
    size_t length = strlen(text);
    return token->length == length && strncmp(token->start, text, length) == 0;
}

static int find_symbol(Token *tokens, int count, int start, const char *symbol) {
    int index;
    for (index = start; index < count; index++) {
        if (token_is(&tokens[index], symbol)) {
            return index;
        }
    }
    return -1;
}

static int match_brace(Token *tokens, int count, int open) {
    int depth = 0;
    int index;
    for (index = open; index < count; index++) {
        if (token_is(&tokens[index], "{")) {
            depth++;
        } else if (token_is(&tokens[index], "}")) {
            depth--;
            if (depth == 0) {
                return index;
            }
        }
    }
    return -1;
}

static void copy_name(char *destination, const Token *token) {
    size_t length = token->length;
    if (length >= MAX_NAME) {
        length = MAX_NAME - 1;
    }
    memcpy(destination, token->start, length);
    destination[length] = '\0';
}

static int collect_items(Token *tokens, int count, Item *items) {
    int item_count = 0;
    int index = 0;
    while (index < count && tokens[index].kind != TOKEN_EOF) {
        if (token_is(&tokens[index], "struct")) {
            int open = find_symbol(tokens, count, index + 1, "{");
            if (open < 0) {
                fatal("struct definition has no body");
            }
            int close = match_brace(tokens, count, open);
            if (close < 0) {
                fatal("unterminated struct definition");
            }
            if (item_count >= MAX_ITEMS || index + 1 >= count) {
                fatal("too many top-level items");
            }
            items[item_count].kind = 1;
            items[item_count].start = index;
            items[item_count].open_brace = open;
            items[item_count].close_brace = close;
            items[item_count].end = close + 1;
            copy_name(items[item_count].name, &tokens[index + 1]);
            item_count++;
            index = close + 1;
            if (index < count && token_is(&tokens[index], ";")) {
                index++;
            }
            continue;
        }
        if (token_is(&tokens[index], "fn")) {
            int open = find_symbol(tokens, count, index + 1, "{");
            if (open < 0) {
                fatal("function definition has no body");
            }
            int close = match_brace(tokens, count, open);
            if (close < 0) {
                fatal("unterminated function definition");
            }
            if (item_count >= MAX_ITEMS || index + 2 >= count) {
                fatal("too many top-level items");
            }
            items[item_count].kind = 2;
            items[item_count].start = index;
            items[item_count].open_brace = open;
            items[item_count].close_brace = close;
            items[item_count].end = close + 1;
            copy_name(items[item_count].name, &tokens[index + 2]);
            item_count++;
            index = close + 1;
            continue;
        }
        index++;
    }
    return item_count;
}

static void emit_token(FILE *output, const Token *token) {
    if (token_is(token, "let")) {
        return;
    }
    if (token_is(token, "string")) {
        fputs("const char * ", output);
        return;
    }
    fwrite(token->start, 1, token->length, output);
    fputc(' ', output);
}

static void emit_range(FILE *output, Token *tokens, int start, int end) {
    int index;
    for (index = start; index < end; index++) {
        emit_token(output, &tokens[index]);
    }
}

static void generate_c(FILE *output, Token *tokens, Item *items, int item_count) {
    int index;
    fputs("/* Generated by the native Silex compiler. */\n", output);
    fputs("#include <math.h>\n#include <stdbool.h>\n#include <stdio.h>\n\n", output);
    fputs("void sx_print(const char *text) { fputs(text, stdout); }\n", output);
    fputs("void sx_print_int(int value) { printf(\"%d\", value); }\n", output);
    fputs("void sx_print_float(float value) { printf(\"%.3f\", (double)value); }\n", output);
    fputs("void sx_print_bool(bool value) { printf(\"%s\", value ? \"true\" : \"false\"); }\n\n", output);
    size_t runtime_index;
    for (runtime_index = 0; runtime_index < sx_runtime_chunk_count; runtime_index++) {
        fputs(sx_runtime_chunks[runtime_index], output);
    }
    fputc('\n', output);

    for (index = 0; index < item_count; index++) {
        if (items[index].kind == 1) {
            fprintf(output, "typedef struct %s { ", items[index].name);
            emit_range(output, tokens, items[index].open_brace + 1, items[index].close_brace);
            fprintf(output, "} %s;\n\n", items[index].name);
        }
    }
    for (index = 0; index < item_count; index++) {
        if (items[index].kind == 2) {
            emit_range(output, tokens, items[index].start + 1, items[index].open_brace);
            fputs(";\n", output);
        }
    }
    fputc('\n', output);
    for (index = 0; index < item_count; index++) {
        if (items[index].kind == 2) {
            emit_range(output, tokens, items[index].start + 1, items[index].close_brace + 1);
            fputs("\n\n", output);
        }
    }
}

static int write_c_file(const char *path, Token *tokens, Item *items, int item_count) {
    FILE *output = fopen(path, "wb");
    if (output == NULL) {
        fprintf(stderr, "silex_compiler: cannot create %s\n", path);
        return 1;
    }
    generate_c(output, tokens, items, item_count);
    if (fclose(output) != 0) {
        fprintf(stderr, "silex_compiler: cannot finish %s\n", path);
        return 1;
    }
    return 0;
}

static bool has_exe_extension(const char *path) {
    size_t length = strlen(path);
    if (length < 4) {
        return false;
    }
    const char *extension = path + length - 4;
    return extension[0] == '.' && tolower((unsigned char)extension[1]) == 'e' &&
           tolower((unsigned char)extension[2]) == 'x' &&
           tolower((unsigned char)extension[3]) == 'e';
}

#ifdef _WIN32
static int find_c_compiler(char *path, int *kind) {
    const char *names[3] = {"gcc.exe", "clang.exe", "cl.exe"};
    int index;
    for (index = 0; index < 3; index++) {
        DWORD length = SearchPathA(NULL, names[index], NULL, MAX_PATH, path, NULL);
        if (length > 0 && length < MAX_PATH) {
            *kind = index;
            return 1;
        }
    }
    return 0;
}

static int compile_windows_exe(const char *c_path, const char *exe_path) {
    char compiler_path[MAX_PATH];
    int kind = 0;
    if (!find_c_compiler(compiler_path, &kind)) {
        fprintf(stderr, "silex_compiler: no C compiler found on PATH; install MinGW-w64 GCC or MSVC, or use -o output.c\n");
        return 1;
    }
    char command[4096];
    if (kind == 2) {
        snprintf(command, sizeof(command), "\"%s\" /std:c11 /O2 \"%s\" gdi32.lib user32.lib /Fe:\"%s\"",
                 compiler_path, c_path, exe_path);
    } else {
        snprintf(command, sizeof(command), "\"%s\" -std=c11 -O2 \"%s\" -lgdi32 -luser32 -o \"%s\"",
                 compiler_path, c_path, exe_path);
    }
    STARTUPINFOA startup;
    PROCESS_INFORMATION process;
    ZeroMemory(&startup, sizeof(startup));
    ZeroMemory(&process, sizeof(process));
    startup.cb = sizeof(startup);
    if (!CreateProcessA(NULL, command, NULL, NULL, FALSE, 0, NULL, NULL, &startup, &process)) {
        fprintf(stderr, "silex_compiler: CreateProcess failed with error %lu\n", GetLastError());
        return 1;
    }
    WaitForSingleObject(process.hProcess, INFINITE);
    DWORD exit_code = 1;
    GetExitCodeProcess(process.hProcess, &exit_code);
    CloseHandle(process.hProcess);
    CloseHandle(process.hThread);
    return (int)exit_code;
}
#endif

int main(int argc, char **argv) {
    if (argc != 4 || strcmp(argv[2], "-o") != 0) {
        fprintf(stderr, "Usage: silex_compiler <input.sx> -o <output.c|output.exe>\n");
        return 2;
    }
    const char *input_path = argv[1];
    const char *output_path = argv[3];
    char *source = read_source(input_path);
    Lexer lexer;
    lexer.source = source;
    lexer.length = strlen(source);
    lexer.position = 0;
    lexer.line = 1;
    lexer.column = 1;
    lexer.tokens = allocate(MAX_TOKENS, sizeof(Token));
    lexer.count = 0;
    tokenize(&lexer);
    Item *items = allocate(MAX_ITEMS, sizeof(Item));
    int item_count = collect_items(lexer.tokens, lexer.count, items);
    int result = 0;

    if (has_exe_extension(output_path)) {
#ifdef _WIN32
        size_t temporary_size = strlen(output_path) + 3;
        char *temporary_c = allocate(temporary_size, 1);
        snprintf(temporary_c, temporary_size, "%s.c", output_path);
        result = write_c_file(temporary_c, lexer.tokens, items, item_count);
        if (result == 0) {
            result = compile_windows_exe(temporary_c, output_path);
        }
        remove(temporary_c);
        free(temporary_c);
#else
        fprintf(stderr, "silex_compiler: EXE output is supported on Windows; use -o output.c on this platform\n");
        result = 1;
#endif
    } else {
        result = write_c_file(output_path, lexer.tokens, items, item_count);
    }

    free(items);
    free(lexer.tokens);
    free(source);
    return result;
}
