FISCAL DO GRUPO — pacote preparado para hospedagem

O QUE ESTA VERSÃO FAZ
- Cadastra participantes.
- Registra manualmente a última atividade de cada participante.
- Mostra Ativo, Pouco ativo ou Avaliar manualmente.
- Nunca remove ninguém automaticamente.
- Pode usar PostgreSQL (DATABASE_URL) ou SQLite para testes locais.
- Inclui endpoint /health para verificar se o site está no ar.

IMPORTANTE SOBRE WHATSAPP
Este projeto AINDA NÃO está conectado ao WhatsApp. Ele não consegue ler mensagens de grupos automaticamente nesta versão. Não escaneie QR code nem forneça senha ou código de verificação a serviços não oficiais. A integração automática precisa ser planejada separadamente, usando uma solução compatível com as regras e recursos oficiais do WhatsApp.

HOSPEDAGEM
O pacote inclui Procfile e render.yaml para facilitar a publicação no Render.
Para manter os dados, configure DATABASE_URL com a URL de um banco PostgreSQL externo. Sem DATABASE_URL, o app usa SQLite local; em hospedagens gratuitas que apagam arquivos ao reiniciar, os dados locais podem ser perdidos.

PASSOS GERAIS
1. Envie este ZIP para um repositório GitHub.
2. No Render, crie um Web Service conectado ao repositório.
3. Configure DATABASE_URL com a URL do banco PostgreSQL.
4. O Render usará: pip install -r requirements.txt e gunicorn main:app.
5. Quando publicar, abra o endereço do site.

Para testar no computador: pip install -r requirements.txt e python main.py.
