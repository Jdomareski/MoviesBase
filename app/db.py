from pathlib import Path
import sqlite3

BASE_DIR = Path(__file__).resolve().parent.parent
DB_PATH = BASE_DIR / "data" / "filmes.db"

SCHEMA_SQL = """
PRAGMA foreign_keys = ON;
PRAGMA journal_mode = WAL;

CREATE TABLE IF NOT EXISTS lookup_listas (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    chave TEXT NOT NULL UNIQUE,
    nome_exibicao TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS lookup_itens (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    lista_id INTEGER NOT NULL REFERENCES lookup_listas(id) ON DELETE CASCADE,
    nome_tipo TEXT NOT NULL,
    expor_nome TEXT NOT NULL,
    clz_id INTEGER,
    ativo INTEGER NOT NULL DEFAULT 1,
    UNIQUE(lista_id, nome_tipo)
);

CREATE TABLE IF NOT EXISTS filmes (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    titulo TEXT NOT NULL,
    titulo_original TEXT,
    ano_lancamento INTEGER,
    mes_lancamento INTEGER,
    dia_lancamento INTEGER,
    tmdb_id INTEGER UNIQUE,
    imdb_id TEXT,
    imdb_url TEXT,
    nota_imdb REAL,
    votos_imdb INTEGER,
    classificacao_audiencia TEXT,
    index_colecao REAL,
    minha_avaliacao REAL,
    localizacao_id INTEGER REFERENCES lookup_itens(id) ON DELETE SET NULL,
    visto INTEGER NOT NULL DEFAULT 0 CHECK (visto IN (0, 1)),
    data_visionamento TEXT,
    notas_usuario TEXT,
    sinopse TEXT,
    caminho_capa TEXT,
    atualizado_em TEXT,
    criado_em TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS generos (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    nome TEXT NOT NULL UNIQUE
);

CREATE TABLE IF NOT EXISTS filme_genero (
    filme_id INTEGER NOT NULL REFERENCES filmes(id) ON DELETE CASCADE,
    genero_id INTEGER NOT NULL REFERENCES generos(id) ON DELETE RESTRICT,
    PRIMARY KEY (filme_id, genero_id)
);

CREATE TABLE IF NOT EXISTS formatos (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    nome TEXT NOT NULL UNIQUE,
    ativo INTEGER NOT NULL DEFAULT 1
);

CREATE TABLE IF NOT EXISTS filme_formato (
    filme_id INTEGER NOT NULL REFERENCES filmes(id) ON DELETE CASCADE,
    formato_id INTEGER NOT NULL REFERENCES formatos(id) ON DELETE RESTRICT,
    PRIMARY KEY (filme_id, formato_id)
);

CREATE TABLE IF NOT EXISTS legendas (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    nome TEXT NOT NULL UNIQUE,
    ativo INTEGER NOT NULL DEFAULT 1
);

CREATE TABLE IF NOT EXISTS filme_legenda (
    filme_id INTEGER NOT NULL REFERENCES filmes(id) ON DELETE CASCADE,
    legenda_id INTEGER NOT NULL REFERENCES legendas(id) ON DELETE RESTRICT,
    PRIMARY KEY (filme_id, legenda_id)
);

CREATE TABLE IF NOT EXISTS pessoas (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    nome_exibicao TEXT NOT NULL,
    nome_ordenacao TEXT,
    tmdb_pessoa_id INTEGER UNIQUE
);

CREATE TABLE IF NOT EXISTS elenco_filme (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    filme_id INTEGER NOT NULL REFERENCES filmes(id) ON DELETE CASCADE,
    pessoa_id INTEGER NOT NULL REFERENCES pessoas(id) ON DELETE RESTRICT,
    personagem TEXT,
    ordem INTEGER NOT NULL DEFAULT 0
);

CREATE TABLE IF NOT EXISTS equipe_filme (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    filme_id INTEGER NOT NULL REFERENCES filmes(id) ON DELETE CASCADE,
    pessoa_id INTEGER NOT NULL REFERENCES pessoas(id) ON DELETE RESTRICT,
    funcao TEXT NOT NULL,
    ordem INTEGER NOT NULL DEFAULT 0
);

CREATE TABLE IF NOT EXISTS filme_links (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    filme_id INTEGER NOT NULL REFERENCES filmes(id) ON DELETE CASCADE,
    descricao TEXT,
    url TEXT NOT NULL,
    tipo TEXT,
    ordem INTEGER NOT NULL DEFAULT 0,
    status_checagem TEXT NOT NULL DEFAULT 'nao_verificado',
    codigo_http INTEGER,
    checagem_em TEXT,
    criado_em TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX IF NOT EXISTS idx_filmes_titulo ON filmes(titulo);
CREATE INDEX IF NOT EXISTS idx_filmes_localizacao ON filmes(localizacao_id);
CREATE INDEX IF NOT EXISTS idx_elenco_filme ON elenco_filme(filme_id, ordem);
CREATE INDEX IF NOT EXISTS idx_equipe_filme ON equipe_filme(filme_id, ordem);
CREATE INDEX IF NOT EXISTS idx_filme_links_filme ON filme_links(filme_id, ordem);
CREATE INDEX IF NOT EXISTS idx_filme_links_status ON filme_links(status_checagem);
"""

LISTAS_PADRAO = [
    ("localizacao", "Localização"),
    ("genero", "Gênero"),
    ("formato", "Formato"),
    ("legenda", "Legendas"),
]

def init_db(db_path: Path = DB_PATH) -> Path:
    db_path.parent.mkdir(parents=True, exist_ok=True)
    with sqlite3.connect(db_path) as conn:
        conn.executescript(SCHEMA_SQL)
        conn.executemany(
            "INSERT OR IGNORE INTO lookup_listas (chave, nome_exibicao) VALUES (?, ?)",
            LISTAS_PADRAO,
        )
        conn.commit()
    return db_path

if __name__ == "__main__":
    criado = init_db()
    print(f"Banco inicializado em: {criado}")
