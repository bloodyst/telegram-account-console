import tkinter as tk
from tkinter import ttk, messagebox
from telethon import TelegramClient, events
from telethon.sessions import StringSession
import asyncio
import json
import os
import threading
from threading import Thread
from collections import defaultdict
from PIL import Image, ImageTk
import io
import qrcode

TEXT = {
    "app_title": "Telegram Account Console",

    "add_account": "Add account",
    "start_all": "Start all",
    "stop_all": "Stop all",
    "qr_auth": "QR authorization",
    "settings": "Delay settings",

    "phone": "Phone number",
    "api_id": "API ID",
    "api_hash": "API Hash",

    "start": "Start",
    "stop": "Stop",
    "edit_messages": "Edit messages",
    "remove_account": "Remove account",

    "first_message_sent": "First message sent to chat",
    "second_message_sent": "Second message sent to chat",

    "error": "Error",
    "bot_started": "Bot started",
    "bot_stopped": "Bot stopped",
}

class TelegramBotGUI:
    def __init__(self, root):
        self.root = root
        self.root.title("Telegram Account Console")
        self.root.geometry("1000x700")

        # Настройки
        self.accounts = []
        self.delay_between = 600  # 10 минут между сообщениями
        self.delay_response = 5  # 5 секунд перед ответом
        self.active_bots = {}  # Активные боты {phone: client}

        # Создаем необходимые папки
        os.makedirs('sessions', exist_ok=True)
        os.makedirs('config', exist_ok=True)

        # Инициализация интерфейса
        self.setup_ui()
        self.load_config()
        self.update_accounts_list()

    def setup_ui(self):
        """Настройка графического интерфейса"""
        # Основной фрейм
        main_frame = ttk.Frame(self.root, padding=10)
        main_frame.pack(fill=tk.BOTH, expand=True)

        # Панель управления
        control_frame = ttk.Frame(main_frame)
        control_frame.pack(fill=tk.X, pady=5)

        # Кнопки управления
        ttk.Button(
            control_frame,
            text="Add account",
            command=self.add_account_dialog
        ).pack(side=tk.LEFT, padx=5)

        ttk.Button(
            control_frame,
            text="QR authorization",
            command=self.start_qr_auth_dialog
        ).pack(side=tk.LEFT, padx=5)

        ttk.Button(
            control_frame,
            text="Delay settings",
            command=self.set_delays_dialog
        ).pack(side=tk.LEFT, padx=5)

        ttk.Button(
            control_frame,
            text="Start all",
            command=lambda: self.start_bots(self.accounts)
        ).pack(side=tk.LEFT, padx=5)

        ttk.Button(
            control_frame,
            text="Stop all",
            command=self.stop_all_bots
        ).pack(side=tk.RIGHT, padx=5)

        # Таблица аккаунтов
        self.tree = ttk.Treeview(
            main_frame,
            columns=("phone", "status", "message1", "message2"),
            show="headings",
            selectmode="extended"
        )

        # Настройка колонок
        self.tree.heading("phone", text="Telephone number")
        self.tree.heading("status", text="Status")
        self.tree.heading("message1", text="First message")
        self.tree.heading("message2", text="Second message")

        self.tree.column("phone", width=150)
        self.tree.column("status", width=100)
        self.tree.column("message1", width=300)
        self.tree.column("message2", width=300)

        # Скроллбар
        scrollbar = ttk.Scrollbar(main_frame, orient="vertical", command=self.tree.yview)
        self.tree.configure(yscrollcommand=scrollbar.set)
        scrollbar.pack(side="right", fill="y")
        self.tree.pack(fill=tk.BOTH, expand=True)

        # Лог действий
        log_frame = ttk.LabelFrame(main_frame, text="Log", padding=10)
        log_frame.pack(fill=tk.BOTH, pady=10)

        self.log = tk.Text(log_frame, height=8, state=tk.DISABLED)
        self.log.pack(fill=tk.BOTH, expand=True)

        # Контекстное меню
        self.setup_context_menu()

    def setup_context_menu(self):
        """Настройка контекстного меню для таблицы"""
        self.context_menu = tk.Menu(self.root, tearoff=0)
        self.context_menu.add_command(label="Start", command=self.start_selected)
        self.context_menu.add_command(label="Stop", command=self.stop_selected)
        self.context_menu.add_separator()
        self.context_menu.add_command(label="Edit", command=self.edit_selected)
        self.context_menu.add_command(label="Delete", command=self.delete_selected)

        self.tree.bind("<Button-3>", self.show_context_menu)

    def show_context_menu(self, event):
        """Показать контекстное меню"""
        item = self.tree.identify_row(event.y)
        if item:
            self.context_menu.post(event.x_root, event.y_root)

    def add_account_dialog(self):
        """Диалог добавления нового аккаунта"""
        dialog = tk.Toplevel(self.root)
        dialog.title("Add account")
        dialog.resizable(False, False)

        fields = [
            ("Telephone number", "phone"),
            ("API ID", "api_id"),
            ("API Hash", "api_hash"),
            ("First message", "message1"),
            ("Second message", "message2")
        ]

        entries = {}
        for i, (label, key) in enumerate(fields):
            ttk.Label(dialog, text=label).grid(row=i, column=0, padx=5, pady=5, sticky="e")
            entry = ttk.Entry(dialog, width=40)
            entry.grid(row=i, column=1, padx=5, pady=5)
            entries[key] = entry

        def save():
            """Сохранение нового аккаунта"""
            account = {key: entry.get() for key, entry in entries.items()}

            # Валидация
            if not account["phone"] or not account["api_id"] or not account["api_hash"]:
                messagebox.showerror("Error", "Please fill in the required fields!")
                return

            try:
                account["api_id"] = int(account["api_id"])
            except ValueError:
                messagebox.showerror("Error", "API ID must be a number!")
                return

            account["session_file"] = f"sessions/{account['phone']}.session"
            self.accounts.append(account)
            self.save_config()
            self.update_accounts_list()
            dialog.destroy()
            messagebox.showinfo("Success", "Account added")

        ttk.Button(dialog, text="Save", command=save).grid(row=len(fields), columnspan=2, pady=10)
        self.center_window(dialog)

    def start_qr_auth_dialog(self):
        """Диалог авторизации через QR-код"""
        dialog = tk.Toplevel(self.root)
        dialog.title("QR authorization")
        dialog.resizable(False, False)

        ttk.Label(dialog, text="API ID:").grid(row=0, column=0, padx=5, pady=5, sticky="e")
        api_id_entry = ttk.Entry(dialog)
        api_id_entry.grid(row=0, column=1, padx=5, pady=5)

        ttk.Label(dialog, text="API Hash:").grid(row=1, column=0, padx=5, pady=5, sticky="e")
        api_hash_entry = ttk.Entry(dialog)
        api_hash_entry.grid(row=1, column=1, padx=5, pady=5)

        ttk.Label(dialog, text="Telephone number:").grid(row=2, column=0, padx=5, pady=5, sticky="e")
        phone_entry = ttk.Entry(dialog)
        phone_entry.grid(row=2, column=1, padx=5, pady=5)

        def start_auth():
            """Начало процесса авторизации"""
            try:
                api_id = int(api_id_entry.get())
                api_hash = api_hash_entry.get()
                phone = phone_entry.get()

                if not all([api_id, api_hash, phone]):
                    messagebox.showerror("Error", "Fill in all fields!")
                    return

                dialog.destroy()
                self.run_qr_auth(phone, api_id, api_hash)
            except ValueError:
                messagebox.showerror("Error", "API ID must be a number!")

        ttk.Button(dialog, text="Start authorization", command=start_auth).grid(row=3, columnspan=2, pady=10)
        self.center_window(dialog)

    def run_qr_auth(self, phone, api_id, api_hash):
        """Процесс авторизации через QR-код"""
        qr_window = tk.Toplevel(self.root)
        qr_window.title(f"QR authorization: {phone}")
        qr_window.resizable(False, False)

        qr_frame = ttk.Frame(qr_window, padding=20)
        qr_frame.pack()

        qr_label = ttk.Label(qr_frame, text="Generate QR-code...")
        qr_label.pack()

        status_label = ttk.Label(qr_frame, text="")
        status_label.pack(pady=10)

        check_button = ttk.Button(
            qr_frame,
            text="Check authorization",
            state=tk.DISABLED
        )
        check_button.pack(pady=10)

        # Запуск авторизации в отдельном потоке
        Thread(
            target=self._qr_auth_thread,
            args=(qr_window, qr_label, status_label, check_button, phone, api_id, api_hash),
            daemon=True
        ).start()

    def _qr_auth_thread(self, qr_window, qr_label, status_label, check_button, phone, api_id, api_hash):
        """Поток для авторизации через QR-код"""
        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)

        try:
            client = TelegramClient(StringSession(), api_id, api_hash)

            # Генерация QR-кода
            qr_login = loop.run_until_complete(client.qr_login())
            qr_url = qr_login.url

            # Создание изображения QR-кода
            qr = qrcode.QRCode(version=1, box_size=10, border=4)
            qr.add_data(qr_url)
            qr.make(fit=True)
            img = qr.make_image(fill_color="black", back_color="white")

            # Конвертация для Tkinter
            img_bytes = io.BytesIO()
            img.save(img_bytes, format='PNG')
            img_bytes.seek(0)
            tk_img = ImageTk.PhotoImage(Image.open(img_bytes))

            # Обновление интерфейса
            self.root.after(0, lambda: qr_label.config(image=tk_img))
            self.root.after(0, lambda: setattr(qr_label, "image", tk_img))
            self.root.after(0, lambda: status_label.config(
                text="Scan the QR code in Telegram:\nSettings → Devices → Scan QR code"
            ))
            self.root.after(0, lambda: check_button.config(state=tk.NORMAL))

            # Обработчик кнопки проверки
            def check_auth():
                try:
                    if loop.run_until_complete(client.is_user_authorized()):
                        # Сохраняем сессию
                        session_str = client.session.save()
                        account = {
                            'phone': phone,
                            'api_id': api_id,
                            'api_hash': api_hash,
                            'session_file': f"sessions/{phone}.session",
                            'message1': "Hello! This is my first message.",
                            'message2': "This is the second message in 10 minutes."
                        }

                        with open(account['session_file'], 'w') as f:
                            f.write(session_str)

                        self.accounts.append(account)
                        self.save_config()
                        self.update_accounts_list()

                        self.root.after(0, lambda: messagebox.showinfo(
                            "Success",
                            f"Account {phone} successfully authorized!"
                        ))
                        qr_window.destroy()
                    else:
                        self.root.after(0, lambda: status_label.config(
                            text="QR code not scanned! Try again."
                        ))
                except Exception as e:
                    self.root.after(0, lambda: status_label.config(
                        text=f"Error: {str(e)}"
                    ))

            self.root.after(0, lambda: check_button.config(command=check_auth))

            # Запуск клиента
            with client:
                client.run_until_disconnected()

        except Exception as e:
            self.root.after(0, lambda: status_label.config(text=f"Error: {str(e)}"))
            self.root.after(0, lambda: check_button.config(state=tk.DISABLED))

    def set_delays_dialog(self):
        """Диалог настройки задержек"""
        dialog = tk.Toplevel(self.root)
        dialog.title("Delay settings")
        dialog.resizable(False, False)

        ttk.Label(dialog, text="Delay before response (sec):").grid(row=0, column=0, padx=5, pady=5, sticky="e")
        delay_resp_entry = ttk.Entry(dialog)
        delay_resp_entry.insert(0, str(self.delay_response))
        delay_resp_entry.grid(row=0, column=1, padx=5, pady=5)

        ttk.Label(dialog, text="Delay between messages (sec):").grid(row=1, column=0, padx=5, pady=5, sticky="e")
        delay_btw_entry = ttk.Entry(dialog)
        delay_btw_entry.insert(0, str(self.delay_between))
        delay_btw_entry.grid(row=1, column=1, padx=5, pady=5)

        def save():
            """Сохранение настроек задержек"""
            try:
                self.delay_response = int(delay_resp_entry.get())
                self.delay_between = int(delay_btw_entry.get())
                self.save_config()
                dialog.destroy()
                messagebox.showinfo("Success", "Setting saved!")
            except ValueError:
                messagebox.showerror("Error", "Please enter correct numbers!")

        ttk.Button(dialog, text="Save", command=save).grid(row=2, columnspan=2, pady=10)
        self.center_window(dialog)

    def update_accounts_list(self):
        """Обновление списка аккаунтов в таблице"""
        self.tree.delete(*self.tree.get_children())

        for acc in self.accounts:
            status = "✅ Active" if acc['phone'] in self.active_bots else "❌ Stopped"
            self.tree.insert("", "end", values=(
                acc['phone'],
                status,
                acc['message1'][:50] + "..." if len(acc['message1']) > 50 else acc['message1'],
                acc['message2'][:50] + "..." if len(acc['message2']) > 50 else acc['message2']
            ))

    def log_message(self, message):
        """Добавление сообщения в лог"""
        self.log.config(state=tk.NORMAL)
        self.log.insert(tk.END, message + "\n")
        self.log.config(state=tk.DISABLED)
        self.log.see(tk.END)

    def start_bots(self, accounts):
        """Запуск выбранных ботов"""
        if not accounts:
            messagebox.showwarning("Error", "No accounts selected!")
            return

        started = 0
        for acc in accounts:
            if acc['phone'] not in self.active_bots:
                Thread(target=self.run_bot, args=(acc,), daemon=True).start()
                started += 1

        self.log_message(f"Started bots: {started}")
        self.update_accounts_list()

    def stop_bot(self, phone):
        """Остановка конкретного бота"""
        if phone in self.active_bots:
            self.active_bots[phone] = False
            self.log_message(f"Stopped bot {phone}...")
            self.update_accounts_list()
            return True
        return False

    def stop_all_bots(self):
        """Остановка всех ботов"""
        stopped = 0
        for acc in self.accounts:
            if self.stop_bot(acc['phone']):
                stopped += 1

        message = f"Stopped bots: {stopped}" if stopped else "No active bots"
        self.log_message(message)

    def start_selected(self):
        """Запуск выделенных ботов"""
        selected = []
        for item in self.tree.selection():
            index = int(self.tree.index(item))
            if 0 <= index < len(self.accounts):
                selected.append(self.accounts[index])

        self.start_bots(selected)

    def stop_selected(self):
        """Остановка выделенных ботов"""
        stopped = 0
        for item in self.tree.selection():
            phone = self.tree.item(item)['values'][0]
            if self.stop_bot(phone):
                stopped += 1

        self.log_message(f"Dedicated bots stopped: {stopped}")

    def delete_selected(self):
        """Удаление выделенных аккаунтов"""
        to_delete = []
        for item in self.tree.selection():
            index = int(self.tree.index(item))
            if 0 <= index < len(self.accounts):
                to_delete.append(index)

        if not to_delete:
            return

        # Удаляем в обратном порядке
        for index in sorted(to_delete, reverse=True):
            phone = self.accounts[index]['phone']
            session_file = f"sessions/{phone}.session"

            if os.path.exists(session_file):
                try:
                    os.remove(session_file)
                except Exception as e:
                    self.log_message(f"Error deleting session {phone}: {str(e)}")

            del self.accounts[index]

        self.save_config()
        self.update_accounts_list()
        self.log_message(f"Accounts deleted: {len(to_delete)}")

    def edit_selected(self):
        """Редактирование выделенного аккаунта"""
        selected = self.tree.selection()
        if len(selected) != 1:
            messagebox.showwarning("Error", "Select one account to edit")
            return

        index = int(self.tree.index(selected[0]))
        if index < 0 or index >= len(self.accounts):
            return

        acc = self.accounts[index]
        dialog = tk.Toplevel(self.root)
        dialog.title("Account edit")
        dialog.resizable(False, False)

        fields = [
            ("Telephone number", "phone", acc['phone'], True),
            ("API ID", "api_id", str(acc['api_id']), True),
            ("API Hash", "api_hash", acc['api_hash'], True),
            ("First message", "message1", acc['message1'], False),
            ("Second message", "message2", acc['message2'], False)
        ]

        entries = {}
        for i, (label, key, value, readonly) in enumerate(fields):
            ttk.Label(dialog, text=label).grid(row=i, column=0, padx=5, pady=5, sticky="e")
            entry = ttk.Entry(dialog, width=40)
            entry.insert(0, value)
            if readonly:
                entry.config(state='readonly')
            entry.grid(row=i, column=1, padx=5, pady=5)
            entries[key] = entry

        def save():
            """Сохранение изменений"""
            self.accounts[index]['message1'] = entries['message1'].get()
            self.accounts[index]['message2'] = entries['message2'].get()

            self.save_config()
            self.update_accounts_list()
            dialog.destroy()
            messagebox.showinfo("Success", "Changes saved!")

        ttk.Button(dialog, text="Save", command=save).grid(row=len(fields), columnspan=2, pady=10)
        self.center_window(dialog)

    def run_bot(self, account):
        """Запуск бота в отдельном потоке"""
        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)

        try:
            self.active_bots[account['phone']] = True
            self.root.after(0, self.update_accounts_list)

            client = TelegramClient(
                StringSession(),
                account['api_id'],
                account['api_hash']
            )

            # Загрузка сессии
            if os.path.exists(account['session_file']):
                with open(account['session_file'], 'r') as f:
                    client.session = StringSession(f.read())

            chat_states = defaultdict(dict)

            @client.on(events.NewMessage(incoming=True))
            async def handler(event):
                """Обработчик входящих сообщений"""
                if not self.active_bots.get(account['phone'], False):
                    return

                chat_id = event.chat_id

                if chat_states[chat_id].get('completed', False):
                    return

                if chat_states[chat_id].get('in_progress', False):
                    return

                if 'first_sent' not in chat_states[chat_id]:
                    chat_states[chat_id]['in_progress'] = True  # <-- ВАЖНО: до sleep

                    await asyncio.sleep(self.delay_response)

                    if not self.active_bots.get(account['phone'], False):
                        chat_states[chat_id]['in_progress'] = False
                        return

                    try:
                        await event.reply(account['message1'])
                        chat_states[chat_id]['first_sent'] = True
                        self.root.after(0, lambda: self.log_message(
                            f"{account['phone']}: The first message has been sent to the chat. {chat_id}"
                        ))

                        # Запуск отправки второго сообщения
                        asyncio.create_task(send_second_message(client, chat_id, account))
                    except Exception as e:
                        self.root.after(0, lambda: self.log_message(f"Error: {str(e)}"))

            async def send_second_message(client, chat_id, account):
                """Отправка второго сообщения"""
                await asyncio.sleep(self.delay_between)

                if (self.active_bots.get(account['phone'], False) and
                        not chat_states[chat_id].get('completed', False)):
                    try:
                        await client.send_message(chat_id, account['message2'])
                        chat_states[chat_id]['completed'] = True
                        chat_states[chat_id]['in_progress'] = False

                        self.root.after(0, lambda: self.log_message(
                            f"{account['phone']}: The 2nd message was sent to the chat. {chat_id}"
                        ))
                    except Exception as e:
                        chat_states[chat_id]['in_progress'] = False
                        self.root.after(0, lambda: self.log_message(f"Error: {str(e)}"))
                    else:
                        chat_states[chat_id]['in_progress'] = False

            with client:
                client.loop.run_until_complete(client.connect())

                if not client.is_user_authorized():
                    self.root.after(0, lambda: self.log_message(
                        f"Authorization error: {account['phone']}"
                    ))
                    return

                self.root.after(0, lambda: self.log_message(f"Bot {account['phone']} started"))
                client.run_until_disconnected()

        except Exception as e:
            self.root.after(0, lambda: self.log_message(
                f"Critical error ({account['phone']}): {str(e)}"
            ))
        finally:
            self.active_bots.pop(account['phone'], None)
            self.root.after(0, self.update_accounts_list)
            self.root.after(0, lambda: self.log_message(f"Bot {account['phone']} stopped"))

    def load_config(self):
        """Загрузка конфигурации из файла"""
        config_file = 'config/settings.json'
        try:
            if os.path.exists(config_file):
                with open(config_file, 'r') as f:
                    data = json.load(f)
                    self.accounts = data.get('accounts', [])
                    self.delay_between = data.get('delay_between', 600)
                    self.delay_response = data.get('delay_response', 5)
        except Exception as e:
            messagebox.showerror("Error", f"Failed to load config: {str(e)}")

    def save_config(self):
        """Сохранение конфигурации в файл"""
        config_file = 'config/settings.json'
        try:
            with open(config_file, 'w') as f:
                json.dump({
                    'accounts': self.accounts,
                    'delay_between': self.delay_between,
                    'delay_response': self.delay_response
                }, f, indent=2)
        except Exception as e:
            messagebox.showerror("Error", f"Failed to load config: {str(e)}")

    def center_window(self, window):
        """Центрирование окна на экране"""
        window.update_idletasks()
        width = window.winfo_width()
        height = window.winfo_height()
        x = (window.winfo_screenwidth() // 2) - (width // 2)
        y = (window.winfo_screenheight() // 2) - (height // 2)
        window.geometry(f'+{x}+{y}')


if __name__ == "__main__":
    root = tk.Tk()
    app = TelegramBotGUI(root)
    root.mainloop()