#!/usr/bin/env python3
"""Silex compiler: a small statically typed language compiled to C11."""

from __future__ import annotations

import argparse
import re
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Optional


class CompileError(Exception):
    def __init__(self, message: str, line: int, column: int, filename: str):
        super().__init__(message)
        self.message = message
        self.line = line
        self.column = column
        self.filename = filename

    def format(self) -> str:
        return f"{self.filename}:{self.line}:{self.column}: error: {self.message}"


@dataclass(frozen=True)
class Token:
    kind: str
    value: str
    line: int
    column: int


class Lexer:
    _number = re.compile(r"(?:\d+\.\d*|\.\d+|\d+)(?:[eE][+-]?\d+)?")
    _identifier = re.compile(r"[A-Za-z_][A-Za-z0-9_]*")
    _two_character_symbols = {"==", "!=", "<=", ">=", "&&", "||"}
    _one_character_symbols = set("+-*/%=<>!(){}[];,.")

    def __init__(self, source: str, filename: str):
        self.source = source
        self.filename = filename
        self.position = 0
        self.line = 1
        self.column = 1

    def error(self, message: str) -> CompileError:
        return CompileError(message, self.line, self.column, self.filename)

    def advance(self, count: int = 1) -> str:
        text = self.source[self.position:self.position + count]
        for char in text:
            if char == "\n":
                self.line += 1
                self.column = 1
            else:
                self.column += 1
        self.position += count
        return text

    def skip_space_and_comments(self) -> None:
        while self.position < len(self.source):
            char = self.source[self.position]
            if char.isspace():
                self.advance()
                continue
            if self.source.startswith("//", self.position):
                while self.position < len(self.source) and self.source[self.position] != "\n":
                    self.advance()
                continue
            if self.source.startswith("/*", self.position):
                self.advance(2)
                while self.position < len(self.source) and not self.source.startswith("*/", self.position):
                    self.advance()
                if self.position >= len(self.source):
                    raise self.error("unterminated block comment")
                self.advance(2)
                continue
            return

    def tokenize(self) -> list[Token]:
        tokens: list[Token] = []
        while True:
            self.skip_space_and_comments()
            if self.position >= len(self.source):
                tokens.append(Token("EOF", "", self.line, self.column))
                return tokens
            line = self.line
            column = self.column
            char = self.source[self.position]
            if char == '"':
                tokens.append(Token("STRING", self.read_string(), line, column))
                continue
            number_match = self._number.match(self.source, self.position)
            if number_match:
                value = self.advance(number_match.end() - self.position)
                tokens.append(Token("NUMBER", value, line, column))
                continue
            identifier_match = self._identifier.match(self.source, self.position)
            if identifier_match:
                value = self.advance(identifier_match.end() - self.position)
                tokens.append(Token("IDENT", value, line, column))
                continue
            two_character = self.source[self.position:self.position + 2]
            if two_character in self._two_character_symbols:
                self.advance(2)
                tokens.append(Token("SYMBOL", two_character, line, column))
                continue
            if char in self._one_character_symbols:
                self.advance()
                tokens.append(Token("SYMBOL", char, line, column))
                continue
            raise self.error(f"unexpected character {char!r}")

    def read_string(self) -> str:
        start_line = self.line
        start_column = self.column
        start = self.position
        self.advance()
        while self.position < len(self.source):
            char = self.source[self.position]
            if char == "\\":
                self.advance()
                if self.position >= len(self.source):
                    break
                self.advance()
                continue
            if char == '"':
                self.advance()
                return self.source[start:self.position]
            if char == "\n":
                break
            self.advance()
        self.line = start_line
        self.column = start_column
        raise CompileError("unterminated string literal", start_line, start_column, self.filename)


@dataclass
class StructDef:
    name: str
    fields: list[tuple[str, str]]


@dataclass
class FunctionDef:
    return_type: str
    name: str
    parameters: list[tuple[str, str]]
    body: "Block"


@dataclass
class Let:
    type_name: str
    name: str
    array_size: Optional["Expr"]
    value: Optional["Expr"]


@dataclass
class ExprStmt:
    expression: "Expr"


@dataclass
class Block:
    statements: list[object]


@dataclass
class If:
    condition: "Expr"
    then_block: Block
    else_branch: Optional[object]


@dataclass
class While:
    condition: "Expr"
    body: Block


@dataclass
class For:
    initial: Optional[object]
    condition: Optional["Expr"]
    step: Optional["Expr"]
    body: Block


@dataclass
class Return:
    value: Optional["Expr"]


@dataclass
class Break:
    pass


@dataclass
class Continue:
    pass


@dataclass
class Literal:
    value: str
    kind: str


@dataclass
class Name:
    name: str


@dataclass
class Unary:
    operator: str
    expression: "Expr"


@dataclass
class Binary:
    left: "Expr"
    operator: str
    right: "Expr"


@dataclass
class Assign:
    target: "Expr"
    value: "Expr"


@dataclass
class Call:
    function: "Expr"
    arguments: list["Expr"]


@dataclass
class Index:
    value: "Expr"
    index: "Expr"


@dataclass
class Member:
    value: "Expr"
    name: str


Expr = object


class Parser:
    def __init__(self, tokens: list[Token], filename: str):
        self.tokens = tokens
        self.filename = filename
        self.position = 0

    @property
    def current(self) -> Token:
        return self.tokens[self.position]

    def error(self, message: str, token: Optional[Token] = None) -> CompileError:
        token = token or self.current
        return CompileError(message, token.line, token.column, self.filename)

    def advance(self) -> Token:
        token = self.current
        if token.kind != "EOF":
            self.position += 1
        return token

    def check(self, value: str) -> bool:
        return self.current.value == value

    def match(self, value: str) -> bool:
        if self.check(value):
            self.advance()
            return True
        return False

    def expect(self, value: str) -> Token:
        if not self.check(value):
            raise self.error(f"expected {value!r}, found {self.current.value!r}")
        return self.advance()

    def expect_identifier(self) -> Token:
        if self.current.kind != "IDENT":
            raise self.error(f"expected an identifier, found {self.current.value!r}")
        return self.advance()

    def parse_program(self) -> list[object]:
        program: list[object] = []
        while self.current.kind != "EOF":
            if self.match("struct"):
                struct = self.parse_struct()
                self.match(";")
                program.append(struct)
            elif self.match("fn"):
                program.append(self.parse_function())
            else:
                raise self.error(f"expected 'struct' or 'fn', found {self.current.value!r}")
        return program

    def parse_type(self) -> str:
        return self.expect_identifier().value

    def parse_struct(self) -> StructDef:
        name = self.expect_identifier().value
        self.expect("{")
        fields: list[tuple[str, str]] = []
        while not self.match("}"):
            if self.current.kind == "EOF":
                raise self.error("unterminated struct definition")
            field_type = self.parse_type()
            field_name = self.expect_identifier().value
            self.expect(";")
            fields.append((field_type, field_name))
        return StructDef(name, fields)

    def parse_function(self) -> FunctionDef:
        return_type = self.parse_type()
        name = self.expect_identifier().value
        self.expect("(")
        parameters: list[tuple[str, str]] = []
        if not self.check(")"):
            while True:
                parameter_type = self.parse_type()
                parameter_name = self.expect_identifier().value
                parameters.append((parameter_type, parameter_name))
                if not self.match(","):
                    break
        self.expect(")")
        body = self.parse_block()
        return FunctionDef(return_type, name, parameters, body)

    def parse_block(self) -> Block:
        self.expect("{")
        statements: list[object] = []
        while not self.match("}"):
            if self.current.kind == "EOF":
                raise self.error("unterminated block")
            statements.append(self.parse_statement())
        return Block(statements)

    def parse_statement(self) -> object:
        if self.match("let"):
            return self.parse_let()
        if self.match("if"):
            return self.parse_if_tail()
        if self.match("while"):
            self.expect("(")
            condition = self.parse_expression()
            self.expect(")")
            return While(condition, self.parse_block())
        if self.match("for"):
            return self.parse_for()
        if self.match("return"):
            value = None if self.check(";") else self.parse_expression()
            self.expect(";")
            return Return(value)
        if self.match("break"):
            self.expect(";")
            return Break()
        if self.match("continue"):
            self.expect(";")
            return Continue()
        if self.check("{"):
            return self.parse_block()
        expression = self.parse_expression()
        self.expect(";")
        return ExprStmt(expression)

    def parse_let(self, consume_semicolon: bool = True) -> Let:
        type_name = self.parse_type()
        name = self.expect_identifier().value
        array_size = None
        if self.match("["):
            array_size = self.parse_expression()
            self.expect("]")
        value = None
        if self.match("="):
            value = self.parse_expression()
        if consume_semicolon:
            self.expect(";")
        return Let(type_name, name, array_size, value)

    def parse_if_tail(self) -> If:
        self.expect("(")
        condition = self.parse_expression()
        self.expect(")")
        then_block = self.parse_block()
        else_branch = None
        if self.match("else"):
            if self.match("if"):
                else_branch = self.parse_if_tail()
            else:
                else_branch = self.parse_block()
        return If(condition, then_block, else_branch)

    def parse_for(self) -> For:
        self.expect("(")
        initial = None
        if self.match("let"):
            initial = self.parse_let(consume_semicolon=False)
        elif not self.check(";"):
            initial = self.parse_expression()
        self.expect(";")
        condition = None if self.check(";") else self.parse_expression()
        self.expect(";")
        step = None if self.check(")") else self.parse_expression()
        self.expect(")")
        return For(initial, condition, step, self.parse_block())

    def parse_expression(self) -> Expr:
        return self.parse_assignment()

    def parse_assignment(self) -> Expr:
        target = self.parse_logical_or()
        if self.match("="):
            return Assign(target, self.parse_assignment())
        return target

    def parse_logical_or(self) -> Expr:
        expression = self.parse_logical_and()
        while self.match("||"):
            expression = Binary(expression, "||", self.parse_logical_and())
        return expression

    def parse_logical_and(self) -> Expr:
        expression = self.parse_equality()
        while self.match("&&"):
            expression = Binary(expression, "&&", self.parse_equality())
        return expression

    def parse_equality(self) -> Expr:
        expression = self.parse_comparison()
        while self.current.value in {"==", "!="}:
            operator = self.advance().value
            expression = Binary(expression, operator, self.parse_comparison())
        return expression

    def parse_comparison(self) -> Expr:
        expression = self.parse_term()
        while self.current.value in {"<", "<=", ">", ">="}:
            operator = self.advance().value
            expression = Binary(expression, operator, self.parse_term())
        return expression

    def parse_term(self) -> Expr:
        expression = self.parse_factor()
        while self.current.value in {"+", "-"}:
            operator = self.advance().value
            expression = Binary(expression, operator, self.parse_factor())
        return expression

    def parse_factor(self) -> Expr:
        expression = self.parse_unary()
        while self.current.value in {"*", "/", "%"}:
            operator = self.advance().value
            expression = Binary(expression, operator, self.parse_unary())
        return expression

    def parse_unary(self) -> Expr:
        if self.current.value in {"-", "+", "!"}:
            operator = self.advance().value
            return Unary(operator, self.parse_unary())
        return self.parse_postfix()

    def parse_postfix(self) -> Expr:
        expression = self.parse_primary()
        while True:
            if self.match("("):
                arguments: list[Expr] = []
                if not self.check(")"):
                    while True:
                        arguments.append(self.parse_expression())
                        if not self.match(","):
                            break
                self.expect(")")
                expression = Call(expression, arguments)
            elif self.match("["):
                index = self.parse_expression()
                self.expect("]")
                expression = Index(expression, index)
            elif self.match("."):
                expression = Member(expression, self.expect_identifier().value)
            else:
                return expression

    def parse_primary(self) -> Expr:
        token = self.current
        if token.kind == "NUMBER":
            self.advance()
            return Literal(token.value, "number")
        if token.kind == "STRING":
            self.advance()
            return Literal(token.value, "string")
        if token.kind == "IDENT":
            self.advance()
            if token.value in {"true", "false"}:
                return Literal(token.value, "bool")
            return Name(token.value)
        if self.match("("):
            expression = self.parse_expression()
            self.expect(")")
            return expression
        raise self.error(f"expected an expression, found {token.value!r}")


class CodeGenerator:
    def __init__(self, program: list[object]):
        self.program = program

    def c_type(self, name: str) -> str:
        return {
            "int": "int",
            "float": "float",
            "bool": "bool",
            "void": "void",
            "string": "const char *",
        }.get(name, name)

    def generate(self) -> str:
        structs = [item for item in self.program if isinstance(item, StructDef)]
        functions = [item for item in self.program if isinstance(item, FunctionDef)]
        lines = [
            "/* Generated by the Silex compiler. Do not edit. */",
            "#include <math.h>",
            "#include <stdbool.h>",
            "#include <stdio.h>",
            "",
            "void sx_print(const char *text) { fputs(text, stdout); }",
            "void sx_print_int(int value) { printf(\"%d\", value); }",
            "void sx_print_float(float value) { printf(\"%.3f\", (double)value); }",
            "void sx_print_bool(bool value) { printf(\"%s\", value ? \"true\" : \"false\"); }",
            "",
            "/* SILEX_RUNTIME */",
            "",
        ]
        for struct in structs:
            lines.append(f"typedef struct {struct.name} {{")
            for field_type, field_name in struct.fields:
                lines.append(f"    {self.c_type(field_type)} {field_name};")
            lines.append(f"}} {struct.name};")
            lines.append("")
        for function in functions:
            lines.append(self.prototype(function) + ";")
        if functions:
            lines.append("")
        for function in functions:
            lines.extend(self.function(function))
            lines.append("")
        return "\n".join(lines).rstrip() + "\n"

    def prototype(self, function: FunctionDef) -> str:
        parameters = ", ".join(
            f"{self.c_type(parameter_type)} {parameter_name}"
            for parameter_type, parameter_name in function.parameters
        )
        if not parameters:
            parameters = "void"
        return f"{self.c_type(function.return_type)} {function.name}({parameters})"

    def function(self, function: FunctionDef) -> list[str]:
        return self.block(function.body, 0, self.prototype(function))

    def block(self, block: Block, indent: int, header: Optional[str] = None) -> list[str]:
        prefix = "    " * indent
        lines = [prefix + (header or "") + (" " if header else "") + "{"]
        for statement in block.statements:
            lines.extend(self.statement(statement, indent + 1))
        lines.append(prefix + "}")
        return lines

    def statement(self, statement: object, indent: int) -> list[str]:
        prefix = "    " * indent
        if isinstance(statement, Let):
            return [prefix + self.let(statement) + ";"]
        if isinstance(statement, ExprStmt):
            return [prefix + self.expression(statement.expression) + ";"]
        if isinstance(statement, Block):
            return self.block(statement, indent)
        if isinstance(statement, If):
            lines = self.block(
                statement.then_block,
                indent,
                f"if ({self.expression(statement.condition)})",
            )
            if statement.else_branch is not None:
                if isinstance(statement.else_branch, If):
                    else_lines = self.statement(statement.else_branch, indent)
                    else_lines[0] = prefix + "else " + else_lines[0][len(prefix):]
                    lines.extend(else_lines)
                else:
                    lines.extend(self.block(statement.else_branch, indent, "else"))
            return lines
        if isinstance(statement, While):
            return self.block(
                statement.body,
                indent,
                f"while ({self.expression(statement.condition)})",
            )
        if isinstance(statement, For):
            initial = "" if statement.initial is None else self.for_initial(statement.initial)
            condition = "" if statement.condition is None else self.expression(statement.condition)
            step = "" if statement.step is None else self.expression(statement.step)
            return self.block(
                statement.body,
                indent,
                f"for ({initial}; {condition}; {step})",
            )
        if isinstance(statement, Return):
            value = "" if statement.value is None else " " + self.expression(statement.value)
            return [prefix + "return" + value + ";"]
        if isinstance(statement, Break):
            return [prefix + "break;"]
        if isinstance(statement, Continue):
            return [prefix + "continue;"]
        raise TypeError(f"unknown statement: {type(statement).__name__}")

    def let(self, statement: Let) -> str:
        result = f"{self.c_type(statement.type_name)} {statement.name}"
        if statement.array_size is not None:
            result += f"[{self.expression(statement.array_size)}]"
        if statement.value is not None:
            result += f" = {self.expression(statement.value)}"
        return result

    def for_initial(self, initial: object) -> str:
        if isinstance(initial, Let):
            return self.let(initial)
        if isinstance(initial, ExprStmt):
            return self.expression(initial.expression)
        return self.expression(initial)  # type: ignore[arg-type]

    def expression(self, expression: Expr) -> str:
        if isinstance(expression, Literal):
            return expression.value
        if isinstance(expression, Name):
            return expression.name
        if isinstance(expression, Unary):
            return f"({expression.operator}{self.expression(expression.expression)})"
        if isinstance(expression, Binary):
            return f"({self.expression(expression.left)} {expression.operator} {self.expression(expression.right)})"
        if isinstance(expression, Assign):
            return f"({self.expression(expression.target)} = {self.expression(expression.value)})"
        if isinstance(expression, Call):
            arguments = ", ".join(self.expression(argument) for argument in expression.arguments)
            return f"{self.expression(expression.function)}({arguments})"
        if isinstance(expression, Index):
            return f"{self.expression(expression.value)}[{self.expression(expression.index)}]"
        if isinstance(expression, Member):
            return f"{self.expression(expression.value)}.{expression.name}"
        raise TypeError(f"unknown expression: {type(expression).__name__}")


def compile_source(source: str, filename: str = "<source>") -> str:
    tokens = Lexer(source, filename).tokenize()
    program = Parser(tokens, filename).parse_program()
    generated = CodeGenerator(program).generate()
    runtime = Path(__file__).with_name("runtime.c").read_text(encoding="utf-8")
    return generated.replace("/* SILEX_RUNTIME */", runtime, 1)


def main(argv: Optional[list[str]] = None) -> int:
    parser = argparse.ArgumentParser(description="Compile a Silex source file to C11")
    parser.add_argument("input", type=Path, help="Silex source file (.sx)")
    parser.add_argument("-o", "--output", type=Path, required=True, help="generated C file")
    args = parser.parse_args(argv)
    try:
        source = args.input.read_text(encoding="utf-8")
        generated = compile_source(source, str(args.input))
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(generated, encoding="utf-8")
    except CompileError as error:
        print(error.format(), file=sys.stderr)
        return 1
    except OSError as error:
        print(f"silex: {error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
