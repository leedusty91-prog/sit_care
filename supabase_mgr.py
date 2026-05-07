import os
from supabase import create_client, Client

SUPABASE_URL = "https://jxyyglkuccpeogqpbjvs.supabase.co"
SUPABASE_KEY = "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJpc3MiOiJzdXBhYmFzZSIsInJlZiI6Imp4eXlnbGt1Y2NwZW9ncXBianZzIiwicm9sZSI6ImFub24iLCJpYXQiOjE3NzgxMTk2ODAsImV4cCI6MjA5MzY5NTY4MH0.UcpWOooXkb_2F9ROWkjGkQkMfw3ITR520zzo6RGAuOg"

class SupabaseManager:
    def __init__(self):
        self.client: Client = create_client(SUPABASE_URL, SUPABASE_KEY)
        self.user = None
        self.profile = None

    def login(self, email, password):
        try:
            response = self.client.auth.sign_in_with_password({"email": email, "password": password})
            self.user = response.user
            return True, "登录成功"
        except Exception as e:
            return False, str(e)

    def register(self, email, password):
        try:
            response = self.client.auth.sign_up({"email": email, "password": password})
            self.user = response.user
            return True, "注册成功，请查收邮件确认"
        except Exception as e:
            return False, str(e)

    def get_pro_status(self):
        if not self.user:
            return False
        try:
            # 查询 profiles 表获取订阅状态
            result = self.client.table("profiles").select("is_pro").eq("id", self.user.id).execute()
            if result.data:
                return result.data[0].get("is_pro", False)
            
            # 如果 profile 还不存在，创建一个默认的
            self.client.table("profiles").insert({"id": self.user.id, "email": self.user.email, "is_pro": False}).execute()
            return False
        except Exception as e:
            print(f"Error fetching Pro status: {e}")
            return False

    def logout(self):
        self.client.auth.sign_out()
        self.user = None
        self.profile = None
