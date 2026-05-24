#!/usr/bin/env python3
"""
StudyFlow - Student Task & Notes Manager
CRUD + Search, Priority Filter, Completion Stats
Persistence: SQLite
GUI: Tkinter
"""

import sqlite3
import tkinter as tk
from tkinter import ttk, messagebox

DB_FILE = "studyflow.db"

# ---------- Database ----------
def init_db():
    conn = sqlite3.connect(DB_FILE)
    c = conn.cursor()
    c.execute('''
        CREATE TABLE IF NOT EXISTS tasks (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            title TEXT NOT NULL,
            description TEXT,
            priority TEXT DEFAULT 'Medium',
            completed INTEGER DEFAULT 0
        )
    ''')
    conn.commit()
    conn.close()

def add_task_db(title, description, priority):
    conn = sqlite3.connect(DB_FILE)
    c = conn.cursor()
    c.execute("INSERT INTO tasks (title, description, priority) VALUES (?, ?, ?)",
              (title, description, priority))
    conn.commit()
    conn.close()

def get_all_tasks():
    conn = sqlite3.connect(DB_FILE)
    c = conn.cursor()
    c.execute("SELECT id, title, description, priority, completed FROM tasks")
    rows = c.fetchall()
    conn.close()
    return rows

def update_task_db(task_id, title, description, priority, completed):
    conn = sqlite3.connect(DB_FILE)
    c = conn.cursor()
    c.execute("""
        UPDATE tasks
        SET title=?, description=?, priority=?, completed=?
        WHERE id=?
    """, (title, description, priority, completed, task_id))
    conn.commit()
    conn.close()

def delete_task_db(task_id):
    conn = sqlite3.connect(DB_FILE)
    c = conn.cursor()
    c.execute("DELETE FROM tasks WHERE id=?", (task_id,))
    conn.commit()
    conn.close()

def search_tasks_db(keyword):
    conn = sqlite3.connect(DB_FILE)
    c = conn.cursor()
    c.execute("""
        SELECT id, title, description, priority, completed
        FROM tasks
        WHERE title LIKE ? OR description LIKE ?
    """, (f'%{keyword}%', f'%{keyword}%'))
    rows = c.fetchall()
    conn.close()
    return rows

def filter_by_priority_db(priority):
    conn = sqlite3.connect(DB_FILE)
    c = conn.cursor()
    c.execute("SELECT id, title, description, priority, completed FROM tasks WHERE priority=?", (priority,))
    rows = c.fetchall()
    conn.close()
    return rows

# ---------- GUI ----------
class StudyFlowApp:
    def __init__(self, root):
        self.root = root
        self.root.title("StudyFlow - Task Manager")
        self.root.geometry("750x500")
        self.root.resizable(True, True)

        # Variables
        self.search_var = tk.StringVar()
        self.priority_filter_var = tk.StringVar(value="All")
        self.current_tasks = []   # stores (id, title, desc, priority, completed)

        # Top frame: Add/Edit
        self.create_input_frame()

        # Middle: Treeview (list of tasks)
        self.create_tree_frame()

        # Bottom: Search, Filter, Stats
        self.create_bottom_frame()

        # Load initial data
        self.refresh_task_list()

    def create_input_frame(self):
        frame = tk.LabelFrame(self.root, text="Add / Edit Task", padx=10, pady=10)
        frame.pack(fill="x", padx=10, pady=5)

        tk.Label(frame, text="Title:").grid(row=0, column=0, sticky="e")
        self.title_entry = tk.Entry(frame, width=40)
        self.title_entry.grid(row=0, column=1, padx=5)

        tk.Label(frame, text="Description:").grid(row=1, column=0, sticky="ne")
        self.desc_text = tk.Text(frame, height=3, width=40)
        self.desc_text.grid(row=1, column=1, padx=5)

        tk.Label(frame, text="Priority:").grid(row=2, column=0, sticky="e")
        self.priority_combo = ttk.Combobox(frame, values=["Low", "Medium", "High"], state="readonly")
        self.priority_combo.set("Medium")
        self.priority_combo.grid(row=2, column=1, sticky="w", padx=5)

        self.edit_id = None  # if not None, we are in edit mode
        self.add_btn = tk.Button(frame, text="Add Task", command=self.add_or_update_task)
        self.add_btn.grid(row=3, column=1, sticky="w", pady=5)

        tk.Button(frame, text="Clear", command=self.clear_inputs).grid(row=3, column=1, sticky="e", padx=10)

    def create_tree_frame(self):
        frame = tk.Frame(self.root)
        frame.pack(fill="both", expand=True, padx=10, pady=5)

        columns = ("ID", "Title", "Description", "Priority", "Completed")
        self.tree = ttk.Treeview(frame, columns=columns, show="headings")
        self.tree.heading("ID", text="ID")
        self.tree.heading("Title", text="Title")
        self.tree.heading("Description", text="Description")
        self.tree.heading("Priority", text="Priority")
        self.tree.heading("Completed", text="Completed")

        self.tree.column("ID", width=40)
        self.tree.column("Title", width=150)
        self.tree.column("Description", width=300)
        self.tree.column("Priority", width=80)
        self.tree.column("Completed", width=80)

        scrollbar = ttk.Scrollbar(frame, orient="vertical", command=self.tree.yview)
        self.tree.configure(yscrollcommand=scrollbar.set)
        self.tree.pack(side="left", fill="both", expand=True)
        scrollbar.pack(side="right", fill="y")

        self.tree.bind("<<TreeviewSelect>>", self.on_task_select)

        # Buttons under tree
        btn_frame = tk.Frame(self.root)
        btn_frame.pack(fill="x", padx=10, pady=5)
        tk.Button(btn_frame, text="Mark Complete", command=self.mark_complete).pack(side="left", padx=5)
        tk.Button(btn_frame, text="Delete", command=self.delete_task).pack(side="left", padx=5)

    def create_bottom_frame(self):
        frame = tk.Frame(self.root)
        frame.pack(fill="x", padx=10, pady=5)

        # Search
        tk.Label(frame, text="Search:").pack(side="left")
        self.search_entry = tk.Entry(frame, textvariable=self.search_var, width=20)
        self.search_entry.pack(side="left", padx=5)
        tk.Button(frame, text="Go", command=self.search_tasks).pack(side="left", padx=2)

        # Priority filter
        tk.Label(frame, text="Filter by Priority:").pack(side="left", padx=(20,5))
        self.filter_combo = ttk.Combobox(frame, textvariable=self.priority_filter_var,
                                         values=["All", "Low", "Medium", "High"], state="readonly")
        self.filter_combo.pack(side="left", padx=5)
        tk.Button(frame, text="Apply Filter", command=self.apply_filter).pack(side="left", padx=2)
        tk.Button(frame, text="Show All", command=self.refresh_task_list).pack(side="left", padx=10)

        # Stats label
        self.stats_label = tk.Label(frame, text="", font=("Arial", 9, "italic"))
        self.stats_label.pack(side="right", padx=10)

    # ---------- Logic ----------
    def refresh_task_list(self):
        """Load all tasks from DB and display."""
        self.current_tasks = get_all_tasks()
        self.display_tasks(self.current_tasks)
        self.update_stats()

    def display_tasks(self, tasks):
        for row in self.tree.get_children():
            self.tree.delete(row)
        for task in tasks:
            id_, title, desc, priority, completed = task
            completed_str = "Yes" if completed else "No"
            self.tree.insert("", "end", values=(id_, title, desc[:50], priority, completed_str))

    def update_stats(self):
        tasks = get_all_tasks()
        total = len(tasks)
        completed = sum(1 for t in tasks if t[4] == 1)
        self.stats_label.config(text=f"📊 {completed}/{total} completed")

    def add_or_update_task(self):
        title = self.title_entry.get().strip()
        description = self.desc_text.get("1.0", tk.END).strip()
        priority = self.priority_combo.get()
        if not title:
            messagebox.showwarning("Warning", "Title cannot be empty.")
            return
        if self.edit_id is None:
            add_task_db(title, description, priority)
        else:
            # update existing – preserve completed status
            # fetch original completed status
            for t in self.current_tasks:
                if t[0] == self.edit_id:
                    completed = t[4]
                    break
            else:
                completed = 0
            update_task_db(self.edit_id, title, description, priority, completed)
            self.edit_id = None
            self.add_btn.config(text="Add Task")
        self.clear_inputs()
        self.refresh_task_list()

    def clear_inputs(self):
        self.title_entry.delete(0, tk.END)
        self.desc_text.delete("1.0", tk.END)
        self.priority_combo.set("Medium")
        self.edit_id = None
        self.add_btn.config(text="Add Task")

    def on_task_select(self, event):
        selected = self.tree.selection()
        if not selected:
            return
        item = self.tree.item(selected[0])
        task_id = item['values'][0]
        # find full task data
        for t in self.current_tasks:
            if t[0] == task_id:
                self.edit_id = task_id
                self.title_entry.delete(0, tk.END)
                self.title_entry.insert(0, t[1])
                self.desc_text.delete("1.0", tk.END)
                self.desc_text.insert("1.0", t[2])
                self.priority_combo.set(t[3])
                self.add_btn.config(text="Update Task")
                break

    def mark_complete(self):
        selected = self.tree.selection()
        if not selected:
            messagebox.showinfo("Info", "Select a task first.")
            return
        item = self.tree.item(selected[0])
        task_id = item['values'][0]
        # get current completed status
        for t in self.current_tasks:
            if t[0] == task_id:
                new_completed = 1 if t[4] == 0 else 0
                update_task_db(task_id, t[1], t[2], t[3], new_completed)
                break
        self.refresh_task_list()

    def delete_task(self):
        selected = self.tree.selection()
        if not selected:
            return
        if messagebox.askyesno("Confirm Delete", "Delete selected task?"):
            item = self.tree.item(selected[0])
            task_id = item['values'][0]
            delete_task_db(task_id)
            self.refresh_task_list()
            if self.edit_id == task_id:
                self.clear_inputs()

    def search_tasks(self):
        keyword = self.search_var.get().strip()
        if not keyword:
            self.refresh_task_list()
            return
        results = search_tasks_db(keyword)
        self.display_tasks(results)
        # don't update stats here because we are showing filtered list
        # but we keep stats fresh globally later.

    def apply_filter(self):
        priority = self.priority_filter_var.get()
        if priority == "All":
            self.refresh_task_list()
        else:
            results = filter_by_priority_db(priority)
            self.display_tasks(results)

# ---------- Main ----------
if __name__ == "__main__":
    init_db()
    root = tk.Tk()
    app = StudyFlowApp(root)
    root.mainloop()