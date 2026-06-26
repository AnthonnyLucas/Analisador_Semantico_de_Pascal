{ Exemplo 2: Programa Pascal com ERROS SEMÂNTICOS propositais }

program ExemploErros;

var
  x      : integer;
  y      : integer;
  y      : real;      { ERRO 1: variável 'y' declarada duas vezes }
  nome   : string;
  ativo  : boolean;

begin
  x    := 10;
  nome := 42;          { ERRO 2: tipo incompatível — 'nome' é string, '42' é integer }

  { ERRO 3: variável não declarada }
  z := 5;

  { ERRO 4: divisão por zero literal }
  x := 10 / 0;

  { ERRO 5: condição do IF não é booleana }
  if x + 1 then
    writeln('ok');

  { ERRO 6: operação aritmética com string }
  nome := nome * 2;

  { Uso correto apenas para mostrar que o resto seria válido }
  ativo := x > 0
end.
