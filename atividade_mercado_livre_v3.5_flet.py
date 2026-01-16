#Programa: Sistema de e-commerce básico com interface gráfica para pedidos, login/cadastro seguros e gerenciamento de estoque. 
#Objetivo: Demonstrar uso dos princípios de banco SQLite e POO em Python vistos em aula aplicando a gerenciamento de vendas
#controle de estoque em tempo real e histórico de pedidos por cliente.
#Autora: Rafaela C Silva 

import flet as ft
import sqlite3
import hashlib

#Gerencia criação de tabelas e conexão com o bd
class BancoDados:
    
    # Conexão única compartilhada por todas as classes filhas, evita o erro de conexão fechada
    _conn = None
    _cursor = None
    
    def __init__(self):
        if BancoDados._conn is None:
            BancoDados._conn = sqlite3.connect("meuBanco.db", check_same_thread=False)
            BancoDados._cursor = BancoDados._conn.cursor()
            
            script_criacao = '''
            CREATE TABLE IF NOT EXISTS clientes(
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                nome TEXT NOT NULL,
                endereco TEXT NOT NULL,
                email TEXT NOT NULL UNIQUE,
                login TEXT NOT NULL UNIQUE
            );

            CREATE TABLE IF NOT EXISTS usuario(
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                email TEXT NOT NULL UNIQUE,
                login TEXT NOT NULL UNIQUE,
                senha TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS produtos(
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                nome TEXT NOT NULL UNIQUE,
                fabricante TEXT NOT NULL,
                preco_unt REAL NOT NULL,
                estoque INTEGER NOT NULL
            );

            CREATE TABLE IF NOT EXISTS pedidos(
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                id_cliente INTEGER NOT NULL,
                data_pedido TEXT DEFAULT (datetime('now')),
                total REAL NOT NULL,
                FOREIGN KEY (id_cliente) REFERENCES clientes(id)
            );

            CREATE TABLE IF NOT EXISTS itens_pedido(
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                id_pedido INTEGER NOT NULL,
                id_produto INTEGER NOT NULL,
                quantidade INTEGER NOT NULL,
                preco_unitario REAL NOT NULL,
                FOREIGN KEY (id_pedido) REFERENCES pedidos(id),
                FOREIGN KEY (id_produto) REFERENCES produtos(id)
            );
            '''
            BancoDados._cursor.executescript(script_criacao)
        
        self.conn = BancoDados._conn
        self.cursor = BancoDados._cursor

#Gerencia clientes no bd
class Clientes(BancoDados):
    def criar_cliente(self, nome, endereco, email, login):
        try:
            self.cursor.execute(
                "INSERT INTO clientes(nome, endereco, email, login) VALUES (?, ?, ?, ?)",
                (nome, endereco, email, login)
            )
            self.conn.commit()
            return True
        except sqlite3.IntegrityError:
            return False
    
    def get_id_cliente_by_login(self, login):
        self.cursor.execute("SELECT id FROM clientes WHERE login=?", (login,))
        resultado = self.cursor.fetchone()
        return resultado[0] if resultado else None

#Gerencia cadastro de produtos no bd, busca e atualização de estoque
class Produtos(BancoDados):
    def __init__(self):
        super().__init__()
        self.cursor.execute('''
        INSERT OR IGNORE INTO produtos(nome, fabricante, preco_unt, estoque) VALUES
        ('Ração', 'Quatree', 150.0, 50),
        ('Bolinha', 'Olympikus', 25.0, 50),
        ('Shampoo pelos pretos', 'Seda', 25.0, 100),
        ('Shampoo pelos brancos', 'Seda', 25.0, 100),
        ('Escova', 'Dog Penteado', 15.0, 20),
        ('Coleira', 'Pet Fino', 40.0, 75),
        ('Caminha', 'Soninho Pet', 200.0, 30)
        ''')
        self.conn.commit()
    
    def listar_produtos_com_estoque(self):
        self.cursor.execute("""
            SELECT id, nome, fabricante, preco_unt, estoque
            FROM produtos WHERE estoque > 0 ORDER BY nome
        """)
        return self.cursor.fetchall()
    
    def get_produto(self, id_produto):
        self.cursor.execute("SELECT nome, preco_unt, estoque FROM produtos WHERE id=?", (id_produto,))
        return self.cursor.fetchone()
    
    def atualizar_estoque(self, id_produto, quantidade):
        self.cursor.execute(
            "UPDATE produtos SET estoque = estoque - ? WHERE id = ?",
            (quantidade, id_produto)
        )
        self.conn.commit() 

#Gerencia login, cadastro e autenticação de usuários
class Usuario(BancoDados):
    def __init__(self):
        super().__init__()
        self.clientes = Clientes()
    
    #Gera hash da senha usando SHA-256
    def hash_senha(self, senha):
        return hashlib.sha256(senha.encode()).hexdigest()
    
    
     #Compara hash da senha digitada com hash armazenado
    def login(self, login, senha):
        senha_hash = self.hash_senha(senha)  
        self.cursor.execute(
            "SELECT id, login FROM usuario WHERE login=? AND senha=?",
            (login, senha_hash)  
        )
        return self.cursor.fetchone()
    
    def cadastrar(self, nome, endereco, email, login, senha):
        try:
            senha_hash = self.hash_senha(senha)  
            self.cursor.execute(
                "INSERT INTO usuario(email, login, senha) VALUES (?, ?, ?)",
                (email, login, senha_hash) 
            )
            usuario_id = self.cursor.lastrowid
            
            if self.clientes.criar_cliente(nome, endereco, email, login):
                self.conn.commit()
                return True
        except sqlite3.IntegrityError:
            return False


#Gerencia criação de pedidos e concsulta de pedidos e itens de pedidos
class Pedidos(BancoDados):
    def __init__(self):
        super().__init__()
    
    def criar_pedido(self, id_cliente, total):
        self.cursor.execute(
            "INSERT INTO pedidos(id_cliente, total) VALUES (?, ?)",
            (id_cliente, total)
        )
        self.conn.commit()
        return self.cursor.lastrowid
    
    def adicionar_item_pedido(self, id_pedido, id_produto, quantidade, preco_unitario):
        self.cursor.execute(
            "INSERT INTO itens_pedido(id_pedido, id_produto, quantidade, preco_unitario) VALUES (?, ?, ?, ?)",
            (id_pedido, id_produto, quantidade, preco_unitario)
        )
        self.conn.commit()
    
    def listar_pedidos_cliente(self, id_cliente):
        self.cursor.execute("""
            SELECT p.id, p.data_pedido, p.total 
            FROM pedidos p 
            WHERE p.id_cliente = ? 
            ORDER BY p.data_pedido DESC
        """, (id_cliente,))
        pedidos = self.cursor.fetchall()
        
        resultado = []
        for pid, data, total in pedidos:
            self.cursor.execute("""
                SELECT pr.nome, ip.quantidade, ip.preco_unitario
                FROM itens_pedido ip
                JOIN produtos pr ON ip.id_produto = pr.id
                WHERE ip.id_pedido = ?
            """, (pid,))
            itens = self.cursor.fetchall()
            resultado.append((pid, data, total, itens))
        return resultado


# Instâncias globais
produtos = Produtos()
usuarios = Usuario()
pedidos = Pedidos()
usuario_logado = {"id": None, "login": None, "id_cliente": None}
carrinho = []

#INTERFACE FLET
#nota pessoal: lembrar que as cores não funcionam como no html/css apagar na revisãp
def criar_barra(page):
    return ft.Row(
        alignment="spaceBetween",
        controls=[
            ft.Text("🛒 Mercadão da Jujuba", size=28, weight="bold", color="#8B4513"),
            ft.Row(
                controls=[
                    ft.Button("Produtos", on_click=lambda e: tela_produtos(page)),
                    ft.Button("Pedidos", on_click=lambda e: tela_pedidos(page)),
                    ft.Button("Login", on_click=lambda e: tela_login(page)),
                    ft.Button("Cadastro", on_click=lambda e: tela_cadastro(page)),
                ]
            )
        ]
    )


def tela_login(page):
    page.controls.clear()
    login = ft.TextField(label="Login", text_style=ft.TextStyle(color="black"), label_style=ft.TextStyle(color="black"))
    senha = ft.TextField(label="Senha", password=True, text_style=ft.TextStyle(color="black"), label_style=ft.TextStyle(color="black"))
    aviso = ft.Text(color="red")

    def entrar(e):
        user = usuarios.login(login.value, senha.value)
        if user:
            usuario_logado["id"], usuario_logado["login"] = user
            id_cliente = usuarios.clientes.get_id_cliente_by_login(user[1])
            usuario_logado["id_cliente"] = id_cliente
            tela_produtos(page)
        else:
            aviso.value = "Login ou senha inválidos"
            page.update()

    page.add(criar_barra(page), ft.Text("Login", size=20, weight="bold", color="black"),
             login, senha, ft.Button("Entrar", on_click=entrar), aviso)
    page.update()


def tela_cadastro(page):
    page.controls.clear()
    nome = ft.TextField(
        label="Nome", 
        text_style=ft.TextStyle(color="black"), 
        label_style=ft.TextStyle(color="black")   
    )
    endereco = ft.TextField(
        label="Endereço",
        text_style=ft.TextStyle(color="black"),
        label_style=ft.TextStyle(color="black")
    )
    email = ft.TextField(
        label="Email",
        text_style=ft.TextStyle(color="black"),
        label_style=ft.TextStyle(color="black")
    )
    login = ft.TextField(
        label="Login",
        text_style=ft.TextStyle(color="black"),
        label_style=ft.TextStyle(color="black")
    )
    senha = ft.TextField(
        label="Senha", 
        password=True,
        text_style=ft.TextStyle(color="black"),
        label_style=ft.TextStyle(color="black")
    )
    aviso = ft.Text()


    def cadastrar(e):
        if usuarios.cadastrar(nome.value, endereco.value, email.value, login.value, senha.value):
            aviso.value = "Usuário e cliente cadastrados com sucesso"
        else:
            aviso.value = "Email ou login já existente"
        page.update()

    page.add(criar_barra(page), ft.Text("Cadastro", size=20, weight="bold", color="black"),
             nome, endereco, email, login, senha, 
             ft.Button("Cadastrar", on_click=cadastrar), aviso)
    page.update()


def tela_produtos(page):
    page.controls.clear()
    aviso = ft.Text(color="red")

    def finalizar_pedido(e):
        if not usuario_logado["id_cliente"]:
            aviso.value = "Você precisa estar logado para finalizar o pedido"
            page.update()
            return

        if len(carrinho) == 0:
            aviso.value = "Carrinho vazio"
            page.update()
            return

        for id_prod, qtd, _ in carrinho:
            produto = produtos.get_produto(id_prod)
            if qtd > produto[2]:
                aviso.value = f"Estoque insuficiente para {produto[0]} (disponível: {produto[2]})"
                page.update()
                return

        total = 0
        for id_prod, qtd, _ in carrinho:
            produto = produtos.get_produto(id_prod)
            total += qtd * produto[1]

        id_pedido = pedidos.criar_pedido(usuario_logado["id_cliente"], total)

        for id_prod, qtd, _ in carrinho:
            produto = produtos.get_produto(id_prod)
            nome_prod, preco_unit, _ = produto
            pedidos.adicionar_item_pedido(id_pedido, id_prod, qtd, preco_unit)
            produtos.atualizar_estoque(id_prod, qtd)

        carrinho.clear()
        aviso.value = "Pedido concluído! Visualize os detalhes na aba Pedidos"
        aviso.color = "green"
        page.update()

   
    grid_produtos = ft.Row(
        wrap=True,  # quebra linha automaticamente
        alignment=ft.MainAxisAlignment.START,
        spacing=10
    )

    for pid, nome, fab, preco, estoque in produtos.listar_produtos_com_estoque():
        qtd = ft.TextField(value="1", width=50)

        def criar_handler(id_produto, preco_unit, nome_prod, qtd_ref):
            def handler(e):
                if not usuario_logado["id"]:
                    aviso.value = "Você precisa estar logado para comprar"
                else:
                    qtd_pedida = int(qtd_ref.value)
                    if qtd_pedida <= 0:
                        aviso.value = "Quantidade inválida"
                        page.update()
                        return

                    produto = produtos.get_produto(id_produto)
                    estoque_atual = produto[2]
                    qtd_no_carrinho = sum(qtd_c for pid_c, qtd_c, _ in carrinho if pid_c == id_produto)

                    if qtd_pedida + qtd_no_carrinho > estoque_atual:
                        aviso.value = f"Quantidade acima do estoque (disponível: {estoque_atual})"
                    else:
                        carrinho.append((id_produto, qtd_pedida, preco_unit))
                        aviso.value = f"{nome_prod} adicionado ao carrinho"
                page.update()
            return handler

        # Cards de produtos
        card_compacto = ft.Card(
            content=ft.Container(
                width=300,  
                height=200,  
                bgcolor="white",
                padding=10,  
                border_radius=8,
                content=ft.Column(
                    spacing=5,  
                    controls=[
                        ft.Text(nome, size=16, weight="bold", color="black"),  
                        ft.Text(fab, size=14, color="black", height=20),  
                        ft.Text(f"R$ {preco:.2f}", size=14, weight="bold", color="#2E8B57"),  
                        ft.Text(f"Est: {estoque}", size=14, color="black"),
                        ft.Row(
                            [
                                qtd,
                                ft.Button(
                                    "Adicionar ao carrinho ➕", 
                                    width=150,
                                    height=50,
                                    on_click=criar_handler(pid, preco, nome, qtd)
                                )
                            ],
                            alignment=ft.MainAxisAlignment.SPACE_BETWEEN
                        )
                    ]
                )
            )
        )
        grid_produtos.controls.append(card_compacto)

    page.add(
        criar_barra(page),
        ft.Text("Produtos", size=20, weight="bold", color="black"),
        aviso,
        grid_produtos,
        ft.Button("Realizar Pedido", on_click=finalizar_pedido)
    )
    page.update()


def tela_pedidos(page):
    page.controls.clear()
    aviso = ft.Text(color="red")
    
    if not usuario_logado["id_cliente"]:
        aviso.value = "Faça login para ver seus pedidos"
        page.add(criar_barra(page), ft.Text("Meus Pedidos", size=20, weight="bold", color="black"), aviso)
        page.update()
        return
    
    meus_pedidos = pedidos.listar_pedidos_cliente(usuario_logado["id_cliente"])
    
    if not meus_pedidos:
        aviso.value = "Nenhum pedido encontrado"
        aviso.color = "blue"
        page.add(criar_barra(page), ft.Text("Meus Pedidos", size=20, weight="bold"), aviso)
        page.update()
        return
    
    lista_pedidos = ft.Column(scroll=ft.ScrollMode.AUTO, expand=True)
    
    for pid, data, total, itens in meus_pedidos:
        card_pedido = ft.Card(
            content=ft.Container(
                bgcolor="white",
                padding=15,
                border_radius=10,
                content=ft.Column([
                    ft.Text(f"Pedido #{pid}", size=18, weight="bold", color="black"),
                    ft.Text(f"Data: {data}", color="black"),
                    ft.Text(f"Total: R$ {total:.2f}", color="black", weight="bold"),
                    ft.Text("Itens:", color="black", size=14, weight="bold"),
                ])
            )
        )
        
        lista_itens = ft.Column()
        for nome_prod, qtd, preco_unit in itens:
            subtotal = qtd * preco_unit
            lista_itens.controls.append(
                ft.Text(f"• {nome_prod} x{qtd} = R$ {subtotal:.2f}", color="black")
            )
        
        card_pedido.content.content.controls.append(lista_itens)
        lista_pedidos.controls.append(card_pedido)
    
    page.add(
        criar_barra(page),
        ft.Text("Meus Pedidos", size=20, weight="bold", color="black"),
        aviso,
        lista_pedidos
    )
    page.update()


def main(page: ft.Page):
    page.title = "Mercadão da Jujuba"
    page.bgcolor = "#EFCA37"
    page.padding = 20
    tela_produtos(page)


if __name__ == "__main__":
    ft.app(target=main)
