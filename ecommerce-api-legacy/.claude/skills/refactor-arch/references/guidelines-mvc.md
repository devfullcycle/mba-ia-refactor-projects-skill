# Guidelines de arquitetura MVC

## Camadas

| Camada | Faz | Não faz | Pode depender de |
| --- | --- | --- | --- |
| **Models** | entidades, acesso a dados, transações, regras da própria entidade | ler requisição, montar resposta HTTP | configuração, conexão com o banco |
| **Controllers** | conduz o caso de uso: valida a entrada, chama models ou serviços, escolhe o resultado | SQL, detalhes de rota, leitura de variáveis de ambiente | models, serviços, views |
| **Views / Routes** | mapeia URL e método para o controller; serializa a resposta com uma lista explícita de campos | regra de negócio, consulta ao banco | controllers |
| **Services** (opcional) | regra que envolve várias entidades ou integração externa | conhecer HTTP | models, configuração |
| **Config** | lê variáveis de ambiente em um único lugar | regra de negócio | nada |
| **Middlewares** | tratamento central de erros, autenticação de rotas, CORS | regra de negócio | configuração |
| **Entry point** | cria a aplicação, conecta as camadas e abre a porta | rota, consulta ou regra | todas |

As dependências seguem um sentido: rotas → controllers → serviços → models. Um model nunca importa um controller. Dependências como conexão, relógio e cliente externo são recebidas por parâmetro ou construtor.

## Estrutura alvo

```
config/          configuração
models/          um arquivo por entidade
controllers/     um arquivo por domínio
routes/          (ou views/) um arquivo por domínio
services/        só quando houver regra entre entidades ou integração
middlewares/     erros e autenticação
<entry point>    no mesmo caminho de antes
```

Mantenha a raiz que o projeto já usa, como `src/`. Siga a convenção do framework quando ela existir: em Django, por exemplo, `views.py` faz o papel de controller, e o template ou serializer, o de view.

## Projeto que já tem camadas

- Aproveite os diretórios existentes. Se há `routes/`, não crie `views/`; se há uma função com a regra, use-a e apague as cópias.
- Crie só a camada que falta e mova para ela o que está no lugar errado.
- Um módulo pronto e sem uso é aproveitado ou removido, nunca duplicado.

## Preservação do contrato

Compare tudo com o registro inicial, inclusive erros estranhos: se o original responde 500 para um corpo vazio, o status continua 500.

Diferenças permitidas:

1. **Dado sensível:** o campo com senha, hash ou chave secreta sai da resposta. Os demais campos ficam.
2. **Erro inesperado:** mesmo status, com mensagem genérica no formato de erro do projeto. O detalhe vai só para o log.
3. **Erro gerado pelo framework**, como JSON inválido: mesmo status, sem stack trace, caminho ou texto do parser.
4. **Entrada que derruba o processo original:** 400 no formato de erro do projeto.
5. **Rota perigosa:** passa a exigir token, como descrito abaixo.
6. **Entrada com sintaxe SQL:** passa a ser tratada como dado.
7. **Ordem que variava entre chamadas:** passa a ser fixa, por id crescente.
8. **Valor que informava a configuração**, como o modo debug: mostra o valor real em vigor.
9. **Saldo ou estoque que ficaria negativo**, por concorrência ou item repetido: usa a recusa que a API já tem para saldo insuficiente.

Se corrigir um finding exigir outra mudança, não corrija. Registre em `Remaining Anti-patterns`, com o motivo. É o caso comum de dados pessoais ou financeiros em rota aberta e de exclusão que deixa registros órfãos.

## Segurança e configuração

- **Rota perigosa** (executa código ou SQL recebido, ou apaga dados em massa): continua existindo e exige o cabeçalho `X-Admin-Token`, comparado em tempo constante com a variável `ADMIN_TOKEN`. Token ausente, errado ou não configurado no servidor: 403, antes de ler o corpo.
- **Resultado de SQL livre:** remova as colunas de senha antes de responder.
- **Segredo da aplicação sem variável definida:** gere um valor aleatório por processo e avise no log. A aplicação continua subindo sem configuração.
- **Credencial sem uso no fluxo:** remova. Nunca mantenha o valor antigo como padrão.
- **`.env.example`:** lista as variáveis com explicação e sem valores secretos.
- **Modo debug:** desligado por padrão, ativado por variável de ambiente.
- **Porta e comando de início:** iguais aos originais.
- **Erro no log:** sem corpo de requisição e sem valores vinculados à consulta. No SQLAlchemy, use `hide_parameters=True`.

## Senhas

- Use o hash com salt que a stack já oferece: `werkzeug.security` no Flask, `crypto.scrypt` no Node.js, bcrypt ou argon2 quando já instalados.
- Busque pelo identificador e verifique o hash depois. Se o identificador não é único, verifique todas as linhas em ordem de id.
- **Banco existente com texto puro:** converta uma vez no início da aplicação, em transação, e pule valores que já têm o prefixo do novo hash.
- **Banco existente com hash fraco:** aceite o formato antigo no login e troque pelo novo depois da verificação bem-sucedida.
- O tamanho da coluna precisa comportar o novo hash.
- Dados de exemplo podem manter a senha inicial no seed, gravada com hash.

## Transações e concorrência

- Escritas que dependem umas das outras ficam em uma transação, com rollback em qualquer falha.
- Requisições simultâneas não dividem uma transação: use uma conexão por requisição. Quando a conexão única é obrigatória, como em SQLite em memória, coloque as transações em fila.
- Verifique e reduza saldo ou estoque na mesma instrução (`UPDATE ... WHERE quantidade >= ?`) e confira se alguma linha mudou.
- Datas trocadas por API moderna mantêm o formato original na resposta, sem acrescentar fuso.
