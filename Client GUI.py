import socket
import threading
import tkinter as tk
from tkinter import scrolledtext, messagebox
import queue

SERVER_IP = "10.153.96.140"
SERVER_PORT = 12345


class ClientGUI:
    def __init__(self, root):
        self.root = root
        self.root.title("Chat Client")

        self.sock = None
        self.running = False
        self.queue = queue.Queue()
        self.client_id = ""

        # ================= CHAT AREA =================
        self.chat_area = scrolledtext.ScrolledText(
            root, width=80, height=25, state="disabled"
        )
        self.chat_area.pack(padx=10, pady=10)

        # ================= ID CLIENT =================
        id_frame = tk.Frame(root)
        id_frame.pack(pady=5)

        tk.Label(id_frame, text="Client ID:").grid(row=0, column=0, padx=5)
        self.id_entry = tk.Entry(id_frame, width=20)
        self.id_entry.grid(row=0, column=1, padx=5)

        self.connect_btn = tk.Button(
            id_frame, text="Connect to Server", command=self.connect
        )
        self.connect_btn.grid(row=0, column=2, padx=10)

        # ================= FORM PESAN =================
        form = tk.Frame(root)
        form.pack(pady=5)

        tk.Label(form, text="Kepada (ID):").grid(row=0, column=0, padx=5)
        self.to_entry = tk.Entry(form, width=20)
        self.to_entry.grid(row=0, column=1, padx=5)

        tk.Label(form, text="Pesan:").grid(row=0, column=2, padx=5)
        self.msg_entry = tk.Entry(form, width=30)
        self.msg_entry.grid(row=0, column=3, padx=5)

        self.send_btn = tk.Button(
            form, text="Send", command=self.send_message, state="disabled"
        )
        self.send_btn.grid(row=0, column=4, padx=10)

        self.root.after(100, self.update_chat)

    # ================= CONNECT =================
    def connect(self):
        self.client_id = self.id_entry.get().strip()
        if not self.client_id:
            messagebox.showerror("Error", "Client ID tidak boleh kosong")
            return

        try:
            self.sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            self.sock.connect((SERVER_IP, SERVER_PORT))
            self.sock.send((self.client_id + "\n").encode())

            resp = self.sock.recv(1024).decode()
            if "CONNECTED" not in resp:
                raise Exception("Gagal konek server")

            self.running = True
            self.connect_btn.config(state="disabled")
            self.send_btn.config(state="normal")

            self.queue.put(f"Terhubung sebagai {self.client_id}")

            threading.Thread(
                target=self.receive_message,
                daemon=True
            ).start()

        except Exception as e:
            messagebox.showerror("Error", str(e))

    # ================= RECEIVE (FIX + TIMESTAMP) =================
    def receive_message(self):
        buffer = ""
        try:
            while self.running:
                data = self.sock.recv(1024)
                if not data:
                    break

                buffer += data.decode()
                while "\n" in buffer:
                    msg, buffer = buffer.split("\n", 1)

                    # ===== BROADCAST =====
                    if "[ALL]" in msg:
                        try:
                            # [2026-01-02 11:39:58] [ALL] anjayannn: halo
                            time_part = msg.split("]")[0] + "]"
                            part = msg.split("[ALL]")[1].strip()
                            sender, text = part.split(":", 1)

                            self.queue.put(
                                f"{time_part} Broadcast dari {sender.strip()}: {text.strip()}"
                            )
                        except:
                            self.queue.put(msg)

                    # ===== PRIVATE =====
                    elif "[PRIVATE]" in msg:
                        try:
                            # [2026-01-02 11:41:07] [PRIVATE]
                            time_part = msg.split("]")[0] + "]"
                            part = msg.split("[PRIVATE]")[1].strip()
                            sender_part, text = part.split(":", 1)
                            sender = sender_part.split("→")[0].strip()

                            self.queue.put(
                                f"{time_part} Pesan dari {sender}: {text.strip()}"
                            )
                        except:
                            self.queue.put(msg)

                    else:
                        self.queue.put(msg)

        except:
            pass

        self.queue.put("Koneksi terputus")

    # ================= SEND =================
    def send_message(self):
        to_id = self.to_entry.get().strip()
        message = self.msg_entry.get().strip()

        if not to_id or not message:
            return

        try:
            # ===== BROADCAST =====
            if to_id.upper() == "ALL":
                self.sock.send(f"ALL:{message}\n".encode())
                self.queue.put("Broadcast berhasil terkirim")

            # ===== PRIVATE =====
            else:
                self.sock.send(f"TO:{to_id}:{message}\n".encode())
                self.queue.put(f"Pesan berhasil terkirim ke {to_id}")

            self.msg_entry.delete(0, tk.END)

        except:
            messagebox.showerror("Error", "Gagal kirim pesan")

    # ================= UI UPDATE =================
    def update_chat(self):
        while not self.queue.empty():
            msg = self.queue.get()
            self.chat_area.config(state="normal")
            self.chat_area.insert(tk.END, msg + "\n")
            self.chat_area.see(tk.END)
            self.chat_area.config(state="disabled")

        self.root.after(100, self.update_chat)


if __name__ == "__main__":
    root = tk.Tk()
    ClientGUI(root)
    root.mainloop()
