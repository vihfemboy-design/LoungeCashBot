print("BOT INICIANDO AQUI")

from telegram.ext import Application, MessageHandler, CommandHandler, filters
import sqlite3

TOKEN = "8560926306:AAFyuNwK4o5wAo0GzYw3QWypGe29R0klO_g"

# Banco de dados
conn = sqlite3.connect("loungecash.db", check_same_thread=False)
cursor = conn.cursor()

cursor.execute("""
CREATE TABLE IF NOT EXISTS users (
    user_id INTEGER PRIMARY KEY,
    username TEXT,
    mensagens INTEGER DEFAULT 0,
    saldo INTEGER DEFAULT 0,
    ultimo_resgate TEXT
)
""")
conn.commit()


# Contador de mensagens
async def contar_mensagem(update, context):
    if update.message.chat.type not in ["group", "supergroup"]:
        return

    user = update.effective_user
    username = user.username or user.first_name

    cursor.execute(
        "SELECT mensagens, saldo FROM users WHERE user_id=?",
        (user.id,)
    )
    row = cursor.fetchone()

    if row is None:
        mensagens = 1
        saldo = 0
        cursor.execute(
            "INSERT INTO users (user_id, username, mensagens, saldo) VALUES (?, ?, ?, ?)",
            (user.id, username, mensagens, saldo)
        )
    else:
        mensagens, saldo = row
        mensagens += 1

        if mensagens % 100 == 0:
            saldo += 10

            await update.message.reply_text(
                f"💸 *LoungeCash creditado!*\n"
                f"@{username} ganhou *L$ 10,00* por atingir *100 mensagens* 🔥",
                parse_mode="Markdown"
            )

        cursor.execute(
            "UPDATE users SET mensagens=?, saldo=?, username=? WHERE user_id=?",
            (mensagens, saldo, username, user.id)
        )

    conn.commit()

# Comando /saldo
async def saldo(update, context):
    user = update.effective_user
    cursor.execute("SELECT saldo, mensagens FROM users WHERE user_id=?", (user.id,))
    row = cursor.fetchone()

    if row:
        await update.message.reply_text(
            f"💼 *LoungeCash*\n\n"
            f"👤 {user.first_name}\n"
            f"💰 Saldo: L$ {row[0]},00\n"
            f"📊 Mensagens: {row[1]}",
            parse_mode="Markdown"
        )
    else:
        await update.message.reply_text("Você ainda não possui LoungeCash.")

# Comando /ranking
async def ranking(update, context):
    cursor.execute(
        "SELECT username, saldo FROM users ORDER BY saldo DESC LIMIT 10"
    )
    dados = cursor.fetchall()

    if not dados:
        await update.message.reply_text("Ainda não há ranking.")
        return

    texto = "🏆 *Ranking LoungeCash* 🏆\n\n"
    for i, (username, saldo) in enumerate(dados, start=1):
        texto += f"{i}. {username} — L$ {saldo},00\n"

    await update.message.reply_text(texto, parse_mode="Markdown")
# Comando /addcash @user valor
async def addcash(update, context):
    if len(context.args) < 2:
        await update.message.reply_text("Uso correto: /addcash @usuario ou Nome 20")
        return

    # Pega o valor do final do comando
    valor_str = context.args[-1]
    nome_usuario = " ".join(context.args[:-1])  # tudo que estiver antes do valor

    try:
        valor = int(valor_str)
    except ValueError:
        await update.message.reply_text("O valor precisa ser um número.")
        return

    # Remove @ se houver
    if nome_usuario.startswith("@"):
        nome_usuario = nome_usuario[1:]

    # Tenta procurar por username primeiro
    cursor.execute("SELECT user_id, saldo FROM users WHERE username=?", (nome_usuario,))
    row = cursor.fetchone()

    if row is None:
        # Se não achou por username, tenta procurar pelo first_name
        cursor.execute("SELECT user_id, saldo FROM users WHERE username IS NULL AND username IS NOT NULL OR username IS NULL;")
        cursor.execute("SELECT user_id, saldo, username FROM users WHERE username IS NULL OR username=?",(nome_usuario,))
        cursor.execute("SELECT user_id, saldo FROM users WHERE username=? OR username IS NULL", (nome_usuario,))
        cursor.execute("SELECT user_id, saldo FROM users WHERE username=? OR username IS NULL", (nome_usuario,))
        cursor.execute("SELECT user_id, saldo FROM users WHERE username=? OR username=?", (nome_usuario, nome_usuario))
        cursor.execute("SELECT user_id, saldo FROM users WHERE username=? OR username IS NULL", (nome_usuario,))
        # Procura pelo first_name se username não existir
        cursor.execute("SELECT user_id, saldo FROM users WHERE username IS NULL AND ? LIKE username", (nome_usuario,))
        cursor.execute("SELECT user_id, saldo FROM users WHERE username IS NULL OR username=?", (nome_usuario,))

        cursor.execute("SELECT user_id, saldo, username FROM users WHERE username=? OR username IS NULL", (nome_usuario,))
        cursor.execute("SELECT user_id, saldo FROM users WHERE username=? OR username IS NULL", (nome_usuario,))
        cursor.execute("SELECT user_id, saldo FROM users WHERE username IS NULL OR username=?", (nome_usuario,))
        cursor.execute("SELECT user_id, saldo FROM users WHERE username=? OR username IS NULL", (nome_usuario,))
        cursor.execute("SELECT user_id, saldo FROM users WHERE username=? OR username IS NULL", (nome_usuario,))

        row = cursor.fetchone()

        if row is None:
            await update.message.reply_text(
                "❌ Usuário não encontrado. Ele precisa ter interagido com o bot pelo menos uma vez."
            )
            return

    user_id, saldo_atual = row
    cursor.execute("UPDATE users SET saldo=? WHERE user_id=?", (saldo_atual + valor, user_id))
    conn.commit()

    await update.message.reply_text(f"💸 {valor} LoungeCash adicionados para {nome_usuario}!")

from datetime import datetime

async def resgatar(update, context):
    user = update.effective_user
    username = user.username or user.first_name
    hoje = datetime.now().date().isoformat()  # formato YYYY-MM-DD

    # Verifica se o usuário existe no banco
    cursor.execute("SELECT saldo, ultimo_resgate FROM users WHERE user_id=?", (user.id,))
    row = cursor.fetchone()

    if row is None:
        # Usuário novo
        cursor.execute(
            "INSERT INTO users (user_id, username, mensagens, saldo, ultimo_resgate) VALUES (?, ?, ?, ?, ?)",
            (user.id, username, 0, 10, hoje)
        )
        conn.commit()
        await update.message.reply_text(
            f"💸 LoungeCash diário resgatado!\n@{username} recebeu *L$10,00* hoje 🔥",
            parse_mode="Markdown"
        )
        return

    saldo, ultimo_resgate = row

    if ultimo_resgate == hoje:
        await update.message.reply_text(
            "❌ Você já resgatou o LoungeCash diário hoje! Volte amanhã."
        )
        return

    # Adiciona L$10
    novo_saldo = saldo + 10
    cursor.execute(
        "UPDATE users SET saldo=?, ultimo_resgate=?, username=? WHERE user_id=?",
        (novo_saldo, hoje, username, user.id)
    )
    conn.commit()

    await update.message.reply_text(
        f"💸 LoungeCash diário resgatado!\n@{username} recebeu *L$10,00* hoje 🔥",
        parse_mode="Markdown"
    )


# Inicialização do bot
app = Application.builder().token(TOKEN).build()

app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, contar_mensagem))
app.add_handler(CommandHandler("saldo", saldo))
app.add_handler(CommandHandler("ranking", ranking))
app.add_handler(CommandHandler("addcash", addcash))
app.add_handler(CommandHandler("resgatar", resgatar))






print("🤖 LoungeCash está rodando...")
app.run_polling()
