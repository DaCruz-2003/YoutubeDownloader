import tkinter as tk
from tkinter import ttk, filedialog, messagebox, simpledialog
import threading
import os
import webbrowser

from pytubefix import YouTube


class BaixadorYouTube:
    def __init__(self, root):
        self.root = root
        self.root.title("Baixador de Vídeos do YouTube")
        self.root.geometry("520x360")
        self.root.resizable(False, False)

        self.destino = os.path.join(os.getcwd(), "Videos")
        self.token_file = os.path.join(os.getcwd(), "pytubefix_tokens.json")

        self._montar_interface()

    # ---------- PO TOKEN (necessário pois o YouTube passou a exigir) ----------
    def _po_token_verifier(self):
        """
        Chamado pelo pytubefix (dentro da thread de download) quando ele
        precisa do PO Token. Como janelas Tkinter só podem ser criadas na
        thread principal, agendamos a criação da janela com root.after e
        esperamos o resultado com um threading.Event.
        Retorna (visitor_data, po_token).
        """
        resultado = {}
        evento = threading.Event()

        def criar_janela():
            def abrir_instrucoes():
                webbrowser.open("https://pytubefix.readthedocs.io/en/latest/user/po_token.html")

            def confirmar():
                resultado["visitor_data"] = entry_visitor.get("1.0", "end").strip()
                resultado["po_token"] = entry_token.get("1.0", "end").strip()
                janela.destroy()
                evento.set()

            def ao_fechar():
                # Se o usuário fechar sem preencher, libera a thread mesmo assim
                janela.destroy()
                evento.set()

            janela = tk.Toplevel(self.root)
            janela.title("PO Token necessário")
            janela.geometry("520x440")
            janela.protocol("WM_DELETE_WINDOW", ao_fechar)
            janela.grab_set()

            texto = (
                "O YouTube exige um PO Token para liberar o download.\n\n"
                "Como obter (em janela anônima do navegador, sem login):\n"
                "1. Abra o vídeo no YouTube.\n"
                "2. Aperte F12 → aba 'Network' (Rede) → filtre por 'v1/player'.\n"
                "3. Dê play no vídeo e clique na requisição que aparecer.\n"
                "4. No corpo (payload) da requisição, procure:\n"
                "   • serviceIntegrityDimensions.poToken\n"
                "   • context -> client ->visitorData\n"
                "5. Cole os valores abaixo e clique em Confirmar."
            )
            tk.Label(janela, text=texto, justify="left", anchor="w").pack(fill="x", padx=10, pady=8)

            tk.Button(janela, text="Abrir guia oficial (documentação)",
                      command=abrir_instrucoes).pack(pady=4)

            tk.Label(janela, text="visitorData:").pack(anchor="w", padx=10)
            entry_visitor = tk.Text(janela, height=3, width=60)
            entry_visitor.pack(padx=10, pady=2)

            tk.Label(janela, text="poToken:").pack(anchor="w", padx=10)
            entry_token = tk.Text(janela, height=3, width=60)
            entry_token.pack(padx=10, pady=2)

            tk.Button(janela, text="Confirmar", bg="#c00", fg="white",
                      command=confirmar).pack(pady=10)

        self.root.after(0, criar_janela)
        evento.wait()  # bloqueia a thread de download até o usuário confirmar

        return resultado.get("visitor_data", ""), resultado.get("po_token", "")

    # ---------- INTERFACE ----------
    def _montar_interface(self):
        padding = {"padx": 10, "pady": 6}

        # URL
        tk.Label(self.root, text="URL do vídeo:").pack(anchor="w", **padding)
        self.entry_url = tk.Entry(self.root, width=70)
        self.entry_url.pack(fill="x", **padding)

        # Pasta de destino
        frame_destino = tk.Frame(self.root)
        frame_destino.pack(fill="x", **padding)

        tk.Label(frame_destino, text="Pasta de destino:").pack(side="left")
        self.label_destino = tk.Label(frame_destino, text=self.destino, fg="gray")
        self.label_destino.pack(side="left", padx=8)

        btn_escolher = tk.Button(self.root, text="Escolher pasta...", command=self._escolher_pasta)
        btn_escolher.pack(anchor="w", **padding)

        # Opções de download
        self.opcao = tk.StringVar(value="video")
        frame_opcoes = tk.Frame(self.root)
        frame_opcoes.pack(anchor="w", **padding)

        tk.Radiobutton(frame_opcoes, text="Vídeo (melhor resolução)",
                        variable=self.opcao, value="video").pack(anchor="w")
        tk.Radiobutton(frame_opcoes, text="Somente áudio",
                        variable=self.opcao, value="audio").pack(anchor="w")
        tk.Radiobutton(frame_opcoes, text="Vídeo + Áudio (dois arquivos)",
                        variable=self.opcao, value="ambos").pack(anchor="w")

        # Botão de download
        self.btn_baixar = tk.Button(self.root, text="Baixar", bg="#c00", fg="white",
                                     font=("Arial", 11, "bold"), command=self._iniciar_download)
        self.btn_baixar.pack(pady=12)

        # Barra de progresso
        self.progresso = ttk.Progressbar(self.root, orient="horizontal", length=460, mode="determinate")
        self.progresso.pack(pady=6)

        # Status
        self.label_status = tk.Label(self.root, text="Aguardando...", fg="gray")
        self.label_status.pack(pady=4)

    # ---------- AÇÕES ----------
    def _escolher_pasta(self):
        pasta = filedialog.askdirectory()
        if pasta:
            self.destino = pasta
            self.label_destino.config(text=self.destino)

    def _iniciar_download(self):
        url = self.entry_url.get().strip()
        if not url:
            messagebox.showwarning("Atenção", "Cole a URL do vídeo antes de baixar.")
            return

        self.btn_baixar.config(state="disabled")
        self.progresso["value"] = 0
        self.label_status.config(text="Conectando ao YouTube...", fg="blue")

        # Roda em thread separada para não travar a interface
        thread = threading.Thread(target=self._baixar, args=(url,), daemon=True)
        thread.start()

    def _callback_progresso(self, stream, chunk, bytes_remaining):
        total = stream.filesize
        baixado = total - bytes_remaining
        percentual = (baixado / total) * 100
        self.progresso["value"] = percentual
        self.root.update_idletasks()

    def _baixar(self, url):
        try:
            os.makedirs(self.destino, exist_ok=True)

            yt = YouTube(
                url,
                on_progress_callback=self._callback_progresso,
                use_po_token=True,
                po_token_verifier=self._po_token_verifier,
                token_file=self.token_file,
            )

            self.label_status.config(
                text=f"Título: {yt.title} | Canal: {yt.author}", fg="blue"
            )

            escolha = self.opcao.get()

            if escolha in ("video", "ambos"):
                self.progresso["value"] = 0
                self.label_status.config(text="Baixando vídeo...", fg="blue")
                ys = yt.streams.get_highest_resolution()
                ys.download(output_path=self.destino)

            if escolha in ("audio", "ambos"):
                self.progresso["value"] = 0
                self.label_status.config(text="Baixando áudio...", fg="blue")
                yd = yt.streams.get_audio_only()
                yd.download(output_path=self.destino)

            self.progresso["value"] = 100
            self.label_status.config(text="Download concluído!", fg="green")
            messagebox.showinfo("Sucesso", f"Download concluído!\nSalvo em: {self.destino}")

        except Exception as e:
            self.label_status.config(text="Erro no download.", fg="red")
            messagebox.showerror("Erro", f"Ocorreu um erro:\n{e}")

        finally:
            self.btn_baixar.config(state="normal")


if __name__ == "__main__":
    root = tk.Tk()
    app = BaixadorYouTube(root)
    root.mainloop()