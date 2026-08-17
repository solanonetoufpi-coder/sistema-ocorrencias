# Sistema de Ocorrências — Web

Versão inicial para transformar o aplicativo Tkinter/SQLite em um site usando Flask.

## Rodar localmente

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python app.py
```

Abra `http://127.0.0.1:5000`.

O banco `ocorrencias.db` é criado automaticamente.

## Próxima etapa para publicar

Para colocar na internet com segurança, o projeto deve receber hospedagem Python, banco PostgreSQL/Supabase e login/perfis de acesso. Ocorrências escolares são dados sensíveis, então não recomendamos deixar a aplicação pública sem autenticação.
