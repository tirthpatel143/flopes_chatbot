import psycopg2
from psycopg2.extras import RealDictCursor
from typing import Dict, Any, List

class DatabaseManager:
    """Manages chat history and feedback in PostgreSQL"""
    def __init__(self, db_config: Dict[str, Any]):
        self.config = db_config
        self.conn = None
        # We assume availability check is done before calling this or inside
        if db_config:
            self.connect()
            self._create_tables()

    def connect(self):
        try:
            self.conn = psycopg2.connect(
                host=self.config.get("host", "localhost"),
                port=self.config.get("port", "5432"),
                dbname=self.config.get("database"),
                user=self.config.get("user"),
                password=self.config.get("password")
            )
            self.conn.autocommit = True
            print(f"✅ Connected to PostgreSQL ({self.config.get('database')})")
        except Exception as e:
            print(f"❌ PostgreSQL Connection Failed: {e}")
            self.conn = None

    def _create_tables(self):
        if not self.conn: return
        try:
            with self.conn.cursor() as cur:
                # Create chat_history table
                cur.execute("""
                    CREATE TABLE IF NOT EXISTS chat_history (
                        id SERIAL PRIMARY KEY,
                        session_id VARCHAR(100),
                        site_id VARCHAR(50),
                        user_query TEXT,
                        bot_response TEXT,
                        intent_summary TEXT,
                        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                        feedback_rating INTEGER,
                        feedback_comment TEXT
                    );
                """)
                # Create index for faster session lookup
                cur.execute("CREATE INDEX IF NOT EXISTS idx_session_id ON chat_history(session_id);")
                cur.execute("CREATE INDEX IF NOT EXISTS idx_site_id ON chat_history(site_id);")
                print("✅ PostgreSQL tables verified/created.")
        except Exception as e:
            print(f"⚠️ Failed to create tables: {e}")

    def log_interaction(self, session_id: str, site_id: str, query: str, response: str, intent: str = None):
        if not self.conn: return
        try:
            with self.conn.cursor() as cur:
                sql = """
                INSERT INTO chat_history (session_id, site_id, user_query, bot_response, intent_summary)
                VALUES (%s, %s, %s, %s, %s)
                RETURNING id;
                """
                cur.execute(sql, (session_id, site_id, query, response, intent))
                return cur.fetchone()[0]
        except Exception as e:
            print(f"⚠️ Failed to log chat: {e}")
            # Try to reconnect
            self.connect()

    def get_history(self, session_id: str, site_id: str, limit: int = 5) -> List[Dict]:
        if not self.conn: return []
        try:
            with self.conn.cursor(cursor_factory=RealDictCursor) as cur:
                cur.execute("""
                    SELECT user_query, bot_response 
                    FROM chat_history 
                    WHERE session_id = %s AND site_id = %s
                    ORDER BY created_at ASC 
                    LIMIT %s
                """, (session_id, site_id, limit))
                return cur.fetchall()
        except Exception as e:
            print(f"⚠️ Failed to retrieve history: {e}")
            return []
