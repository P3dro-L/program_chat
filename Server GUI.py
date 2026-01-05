import socket
import threading
import tkinter as tk
from tkinter import scrolledtext
import datetime

HOST = "0.0.0.0"
PORT = 12345


class ChatServer:
    def __init__(self, root):
        self.root = root
        self.root.title("Chat Server (ADMIN)")

        self.clients = {}  # {client_id: socket}
        self.lock = threading.Lock()

        self.text_area = scrolledtext.ScrolledText(
            root, width=90, height=30
        )
        self.text_area.pack(padx=10, pady=10)

        self.start_btn = tk.Button(
            root, text="Start Server", command=self.start_server
        )
        self.start_btn.pack(pady=5)

    # ================= UTIL =================
    def now(self):
        # TIMESTAMP LENGKAP
        return datetime.datetime.now().strftime("[%Y-%m-%d %H:%M:%S]")

    def log(self, msg):
        self.text_area.insert(tk.END, msg + "\n")
        self.text_area.see(tk.END)

    # ================= SEND =================
    def send_private(self, target_id, message):
        with self.lock:
            if target_id in self.clients:
                self.clients[target_id].send((message + "\n").encode())
                return True
        return False

    def broadcast(self, sender_id, message):
        with self.lock:
            for cid, sock in self.clients.items():
                if cid != sender_id:
                    sock.send((message + "\n").encode())

    # ================= CLIENT HANDLER =================
    def handle_client(self, sock, client_id):
        self.log(f"{self.now()} Client terhubung: {client_id}")

        with self.lock:
            self.clients[client_id] = sock

        buffer = ""
        try:
            while True:
                data = sock.recv(1024)
                if not data:
                    break

                buffer += data.decode()
                while "\n" in buffer:
                    msg, buffer = buffer.split("\n", 1)

                    # ===== BROADCAST =====
                    if msg.startswith("ALL:"):
                        text = msg[4:]
                        log = f"{self.now()} [BROADCAST] {client_id}: {text}"
                        self.log(log)
                        self.broadcast(client_id, log)

                    # ===== PRIVATE =====
                    elif msg.startswith("TO:"):
                        try:
                            _, target, text = msg.split(":", 2)
                            log = f"{self.now()} [PRIVATE] {client_id} → {target}: {text}"
                            self.log(log)
                            self.send_private(target, log)
                        except:
                            pass
        except Exception as e:
            self.log(f"{self.now()} Error {client_id}: {e}")

        finally:
            with self.lock:
                if client_id in self.clients:
                    del self.clients[client_id]

            sock.close()
            self.log(f"{self.now()} Client {client_id} terputus")

    # ================= SERVER =================
    def accept_clients(self):
        while True:
            sock, _ = self.server_socket.accept()
            client_id = sock.recv(1024).decode().strip()

            with self.lock:
                if client_id in self.clients:
                    sock.close()
                    continue

            sock.send("CONNECTED\n".encode())

            threading.Thread(
                target=self.handle_client,
                args=(sock, client_id),
                daemon=True
            ).start()

    def start_server(self):
        self.server_socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        self.server_socket.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        self.server_socket.bind((HOST, PORT))
        self.server_socket.listen(10)

        self.log(f"{self.now()} Server berjalan di {HOST}:{PORT}")
        self.start_btn.config(state="disabled")

        threading.Thread(
            target=self.accept_clients,
            daemon=True
        ).start()


if __name__ == "__main__":
    root = tk.Tk()
    ChatServer(root)
    root.mainloop()
