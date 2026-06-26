{ Exemplo 1: Programa Pascal CORRETO — sem erros semânticos }

program CalculaMedia;

var
  nota1, nota2, nota3 : integer;
  media               : real;
  nome                : string;
  aprovado            : boolean;

begin
  nome  := 'Maria';
  nota1 := 8;
  nota2 := 7;
  nota3 := 9;

  media := (nota1 + nota2 + nota3) / 3;

  aprovado := media >= 6.0;

  if aprovado then
    writeln('Aprovado!')
  else
    writeln('Reprovado.');

  writeln(nome);
  writeln(media)
end.
