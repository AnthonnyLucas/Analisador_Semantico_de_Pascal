{ Exemplo 3: Loops com FOR e WHILE — programa correto }

program TestaLoops;

var
  i       : integer;
  soma    : integer;
  limite  : integer;

begin
  soma   := 0;
  limite := 10;

  { Soma de 1 até 10 com FOR }
  for i := 1 to limite do
    soma := soma + i;

  writeln(soma);

  { Contagem regressiva com WHILE }
  i := 5;
  while i > 0 do
  begin
    writeln(i);
    i := i - 1
  end
end.
