#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
改行コード変換ツール（拡張版）
プロジェクト内の指定されたファイルの改行コードを任意の形式に変換し、詳細なレポートを生成する

機能:
- 多種改行コード対応（CRLF、LF、CR）
- 自動検出機能
- 双方向変換（任意の形式から任意の形式へ）
- ファイルタイプ選択（C#ファイル、Dockerfile、全てのテキストファイル）
- オプションのバックアップ機能
- 正確な進捗表示
- 詳細なレポート生成

必要なライブラリ:
    pip install tkinter (通常はPythonに標準で含まれています)
"""

import os
import tkinter as tk
from tkinter import ttk, filedialog, messagebox, scrolledtext
from datetime import datetime
import shutil
import threading
from enum import Enum

class LineEndingType(Enum):
    """改行コードの種類"""
    CRLF = ("CRLF", b'\r\n', "Windows")
    LF = ("LF", b'\n', "Unix/Linux/macOS")
    CR = ("CR", b'\r', "旧Mac")
    AUTO = ("自動検出", None, "自動検出")
    
    def __init__(self, display_name, bytes_value, description):
        self.display_name = display_name
        self.bytes_value = bytes_value
        self.description = description

class ConversionMode(Enum):
    """変換モード"""
    AUTO_TO_SPECIFIED = ("自動検出→指定形式", "検出された形式から指定形式に変換")
    SPECIFIED_TO_SPECIFIED = ("指定形式→指定形式", "指定された形式から指定形式に変換")

class LineEndingConverterEnhanced:
    def __init__(self, root):
        self.root = root
        self.root.title("改行コード変換ツール - 多形式対応版")
        self.root.geometry("900x800")
        self.root.resizable(True, True)
        
        # 変数の初期化
        self.target_path = tk.StringVar()
        self.create_backup = tk.BooleanVar(value=False)
        self.exclude_dirs = tk.StringVar(value="bin,obj,.vs,.git,packages")
        self.file_type = tk.StringVar(value="cs")
        self.conversion_mode = tk.StringVar(value="auto_to_specified")
        self.input_format = tk.StringVar(value="AUTO")
        self.output_format = tk.StringVar(value="LF")
        self.show_detection_info = tk.BooleanVar(value=True)
        self.report_data = []
        
        self.setup_ui()
        
    def setup_ui(self):
        """UIコンポーネントの設定"""
        # メインフレーム
        main_frame = ttk.Frame(self.root, padding="10")
        main_frame.grid(row=0, column=0, sticky=(tk.W, tk.E, tk.N, tk.S))
        
        # パス選択セクション
        path_frame = ttk.LabelFrame(main_frame, text="対象パスの選択", padding="10")
        path_frame.grid(row=0, column=0, columnspan=2, sticky=(tk.W, tk.E), pady=(0, 10))
        
        ttk.Label(path_frame, text="変換対象のディレクトリ:").grid(row=0, column=0, sticky=tk.W, pady=(0, 5))
        
        path_entry_frame = ttk.Frame(path_frame)
        path_entry_frame.grid(row=1, column=0, sticky=(tk.W, tk.E), pady=(0, 10))
        path_entry_frame.columnconfigure(0, weight=1)
        
        self.path_entry = ttk.Entry(path_entry_frame, textvariable=self.target_path, width=60)
        self.path_entry.grid(row=0, column=0, sticky=(tk.W, tk.E), padx=(0, 5))
        
        ttk.Button(path_entry_frame, text="参照", command=self.browse_directory).grid(row=0, column=1)
        
        # 変換設定セクション（新規追加）
        conversion_frame = ttk.LabelFrame(main_frame, text="変換設定", padding="10")
        conversion_frame.grid(row=1, column=0, columnspan=2, sticky=(tk.W, tk.E), pady=(0, 10))
        
        # 変換モード選択
        ttk.Label(conversion_frame, text="変換モード:").grid(row=0, column=0, sticky=tk.W, pady=(0, 5))
        mode_frame = ttk.Frame(conversion_frame)
        mode_frame.grid(row=1, column=0, sticky=tk.W, pady=(0, 10))
        
        ttk.Radiobutton(mode_frame, text="自動検出→指定形式", 
                       variable=self.conversion_mode, value="auto_to_specified",
                       command=self.on_mode_change).pack(side=tk.LEFT, padx=(0, 15))
        ttk.Radiobutton(mode_frame, text="指定形式→指定形式", 
                       variable=self.conversion_mode, value="specified_to_specified",
                       command=self.on_mode_change).pack(side=tk.LEFT)
        
        # 入力・出力形式選択
        format_frame = ttk.Frame(conversion_frame)
        format_frame.grid(row=2, column=0, sticky=(tk.W, tk.E), pady=(0, 10))
        format_frame.columnconfigure(1, weight=1)
        format_frame.columnconfigure(3, weight=1)
        
        # 入力形式
        ttk.Label(format_frame, text="入力形式:").grid(row=0, column=0, sticky=tk.W, padx=(0, 5))
        self.input_combo = ttk.Combobox(format_frame, textvariable=self.input_format, 
                                       values=["AUTO", "CRLF", "LF", "CR"], state="readonly", width=15)
        self.input_combo.grid(row=0, column=1, sticky=tk.W, padx=(0, 20))
        
        # 出力形式
        ttk.Label(format_frame, text="出力形式:").grid(row=0, column=2, sticky=tk.W, padx=(0, 5))
        self.output_combo = ttk.Combobox(format_frame, textvariable=self.output_format,
                                        values=["CRLF", "LF", "CR"], state="readonly", width=15)
        self.output_combo.grid(row=0, column=3, sticky=tk.W)
        
        # 検出情報表示オプション
        ttk.Checkbutton(conversion_frame, text="変換前に各ファイルの改行形式を表示する",
                       variable=self.show_detection_info).grid(row=3, column=0, sticky=tk.W, pady=(5, 0))
        
        # オプション設定セクション
        options_frame = ttk.LabelFrame(main_frame, text="オプション設定", padding="10")
        options_frame.grid(row=2, column=0, columnspan=2, sticky=(tk.W, tk.E), pady=(0, 10))

        # ファイルタイプ選択
        ttk.Label(options_frame, text="対象ファイルタイプ:").grid(row=0, column=0, sticky=tk.W, pady=(0, 5))
        file_type_frame = ttk.Frame(options_frame)
        file_type_frame.grid(row=1, column=0, sticky=tk.W, pady=(0, 10))

        ttk.Radiobutton(file_type_frame, text="C#プロジェクト (*.cs, *.csproj, *.sln)",
                       variable=self.file_type, value="cs").pack(side=tk.LEFT, padx=(0, 15))
        ttk.Radiobutton(file_type_frame, text="Dockerfile",
                       variable=self.file_type, value="dockerfile").pack(side=tk.LEFT, padx=(0, 15))
        ttk.Radiobutton(file_type_frame, text="全てのファイル",
                       variable=self.file_type, value="all").pack(side=tk.LEFT)

        # バックアップオプション
        ttk.Checkbutton(options_frame, text="バックアップファイルを作成する",
                       variable=self.create_backup).grid(row=2, column=0, sticky=tk.W, pady=(5, 5))

        # 除外ディレクトリ
        ttk.Label(options_frame, text="除外ディレクトリ (カンマ区切り):").grid(row=3, column=0, sticky=tk.W, pady=(5, 2))
        ttk.Entry(options_frame, textvariable=self.exclude_dirs, width=60).grid(row=4, column=0, sticky=(tk.W, tk.E), pady=(0, 5))
        
        # 実行ボタン
        button_frame = ttk.Frame(main_frame)
        button_frame.grid(row=3, column=0, columnspan=2, pady=(0, 10))
        
        self.convert_button = ttk.Button(button_frame, text="変換実行", command=self.start_conversion)
        self.convert_button.pack(side=tk.LEFT, padx=(0, 10))
        
        ttk.Button(button_frame, text="レポート保存", command=self.save_report).pack(side=tk.LEFT, padx=(0, 10))
        ttk.Button(button_frame, text="クリア", command=self.clear_log).pack(side=tk.LEFT)
        
        # プログレスバー
        self.progress = ttk.Progressbar(main_frame, mode='determinate')
        self.progress.grid(row=4, column=0, columnspan=2, sticky=(tk.W, tk.E), pady=(0, 10))
        
        # ログ表示エリア
        log_frame = ttk.LabelFrame(main_frame, text="実行ログ・レポート", padding="10")
        log_frame.grid(row=5, column=0, columnspan=2, sticky=(tk.W, tk.E, tk.N, tk.S), pady=(0, 10))
        
        self.log_text = scrolledtext.ScrolledText(log_frame, height=20, width=80)
        self.log_text.grid(row=0, column=0, sticky=(tk.W, tk.E, tk.N, tk.S))
        
        # グリッドの重み設定
        self.root.columnconfigure(0, weight=1)
        self.root.rowconfigure(0, weight=1)
        main_frame.columnconfigure(0, weight=1)
        main_frame.rowconfigure(5, weight=1)
        path_frame.columnconfigure(0, weight=1)
        conversion_frame.columnconfigure(0, weight=1)
        options_frame.columnconfigure(0, weight=1)
        log_frame.columnconfigure(0, weight=1)
        log_frame.rowconfigure(0, weight=1)
        
        # 初期状態設定
        self.on_mode_change()
        
    def on_mode_change(self):
        """変換モード変更時の処理"""
        if self.conversion_mode.get() == "auto_to_specified":
            self.input_combo.config(state="disabled")
            self.input_format.set("AUTO")
        else:
            self.input_combo.config(state="readonly")
            if self.input_format.get() == "AUTO":
                self.input_format.set("CRLF")
    
    def browse_directory(self):
        """ディレクトリ選択ダイアログを表示"""
        directory = filedialog.askdirectory(title="変換対象のディレクトリを選択")
        if directory:
            self.target_path.set(directory)
            
    def log_message(self, message):
        """ログメッセージを表示"""
        self.log_text.insert(tk.END, f"{message}\n")
        self.log_text.see(tk.END)
        self.root.update_idletasks()
        
    def clear_log(self):
        """ログをクリア"""
        self.log_text.delete(1.0, tk.END)
        self.report_data = []
    
    def detect_line_ending(self, content):
        """ファイル内容の改行コードを検出"""
        crlf_count = content.count(b'\r\n')
        lf_count = content.count(b'\n') - crlf_count  # CRLF内のLFを除外
        cr_count = content.count(b'\r') - crlf_count  # CRLF内のCRを除外
        
        # 最も多い改行コードを返す
        counts = {
            LineEndingType.CRLF: crlf_count,
            LineEndingType.LF: lf_count,
            LineEndingType.CR: cr_count
        }
        
        if sum(counts.values()) == 0:
            return None  # 改行なし
        
        detected_type = max(counts, key=counts.get)
        return detected_type, counts
    
    def convert_line_ending(self, content, from_type, to_type):
        """改行コードを変換"""
        if from_type == to_type:
            return content, False  # 変換不要
        
        # まず全ての改行を統一形式（LF）に変換
        if from_type == LineEndingType.CRLF:
            normalized = content.replace(b'\r\n', b'\n')
        elif from_type == LineEndingType.CR:
            normalized = content.replace(b'\r', b'\n')
        else:  # LF
            normalized = content
        
        # 目標形式に変換
        if to_type == LineEndingType.CRLF:
            converted = normalized.replace(b'\n', b'\r\n')
        elif to_type == LineEndingType.CR:
            converted = normalized.replace(b'\n', b'\r')
        else:  # LF
            converted = normalized
        
        return converted, content != converted
    
    def find_target_files(self, directory):
        """指定されたディレクトリ内の対象ファイルを検索"""
        target_files = []
        exclude_list = [d.strip() for d in self.exclude_dirs.get().split(',') if d.strip()]
        file_type = self.file_type.get()

        for root, dirs, files in os.walk(directory):
            # 除外ディレクトリをフィルタリング
            dirs[:] = [d for d in dirs if d not in exclude_list]

            for file in files:
                should_include = False

                if file_type == "cs":
                    should_include = (file.endswith('.cs') or
                                    file.endswith('.csproj') or
                                    file.endswith('.sln'))
                elif file_type == "dockerfile":
                    should_include = (file.lower() == 'dockerfile' or
                                    file.lower().startswith('dockerfile.') or
                                    file.lower().endswith('.dockerfile'))
                elif file_type == "all":
                    # テキストファイルかどうかを簡単にチェック
                    should_include = self.is_text_file(os.path.join(root, file))

                if should_include:
                    target_files.append(os.path.join(root, file))

        return target_files

    def is_text_file(self, file_path):
        """ファイルがテキストファイルかどうかを判定"""
        try:
            # バイナリファイルを除外するための簡単なチェック
            with open(file_path, 'rb') as f:
                chunk = f.read(1024)
                if b'\0' in chunk:  # NULL文字があればバイナリファイル
                    return False

            # 一般的なテキストファイル拡張子
            text_extensions = {
                '.txt', '.md', '.py', '.js', '.html', '.css', '.xml', '.json',
                '.yml', '.yaml', '.ini', '.cfg', '.conf', '.log', '.sql',
                '.sh', '.bat', '.ps1', '.cs', '.csproj', '.sln', '.java', '.cpp', '.c', '.h',
                '.php', '.rb', '.go', '.rs', '.ts', '.jsx', '.tsx', '.vue',
                '.scss', '.sass', '.less', '.gitignore', '.gitattributes'
            }

            file_ext = os.path.splitext(file_path)[1].lower()
            filename = os.path.basename(file_path).lower()

            # 拡張子チェック
            if file_ext in text_extensions:
                return True

            # 特定のファイル名チェック
            if filename in ['dockerfile', 'makefile', 'readme', 'license', 'changelog']:
                return True

            return False
        except:
            return False
    
    def analyze_and_convert_file(self, file_path):
        """ファイルの分析と変換"""
        try:
            with open(file_path, 'rb') as f:
                content = f.read()
            
            # 改行コード検出
            detection_result = self.detect_line_ending(content)
            if detection_result is None:
                return {
                    'success': True,
                    'converted': False,
                    'message': '改行なし',
                    'from_type': None,
                    'to_type': None,
                    'line_counts': {}
                }
            
            detected_type, line_counts = detection_result
            
            # 変換設定の取得
            conversion_mode = self.conversion_mode.get()
            output_type = getattr(LineEndingType, self.output_format.get())
            
            if conversion_mode == "auto_to_specified":
                input_type = detected_type
            else:
                input_type = getattr(LineEndingType, self.input_format.get())
                # 指定形式と異なる場合はスキップまたはエラー
                if detected_type != input_type and sum(line_counts.values()) > 0:
                    return {
                        'success': True,
                        'converted': False,
                        'message': f'指定形式({input_type.display_name})と異なる形式({detected_type.display_name})が検出されました',
                        'from_type': detected_type,
                        'to_type': output_type,
                        'line_counts': line_counts
                    }
            
            # 変換実行
            converted_content, was_converted = self.convert_line_ending(content, input_type, output_type)
            
            if not was_converted:
                return {
                    'success': True,
                    'converted': False,
                    'message': f'既に{output_type.display_name}形式',
                    'from_type': input_type,
                    'to_type': output_type,
                    'line_counts': line_counts
                }
            
            # バックアップ作成
            backup_path = None
            if self.create_backup.get():
                backup_path = f"{file_path}.backup_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
                shutil.copy2(file_path, backup_path)
            
            # ファイル書き込み
            with open(file_path, 'wb') as f:
                f.write(converted_content)
            
            return {
                'success': True,
                'converted': True,
                'message': f'{input_type.display_name} → {output_type.display_name} 変換完了',
                'from_type': input_type,
                'to_type': output_type,
                'line_counts': line_counts,
                'backup_path': backup_path
            }
            
        except Exception as e:
            return {'success': False, 'error': str(e)}
    
    def start_conversion(self):
        """変換処理を開始（別スレッドで実行）"""
        if not self.target_path.get():
            messagebox.showerror("エラー", "対象ディレクトリを選択してください。")
            return
        
        if not os.path.exists(self.target_path.get()):
            messagebox.showerror("エラー", "指定されたディレクトリが存在しません。")
            return
        
        # 入力・出力形式の検証
        if (self.conversion_mode.get() == "specified_to_specified" and 
            self.input_format.get() == self.output_format.get()):
            messagebox.showwarning("警告", "入力形式と出力形式が同じです。変換の必要がありません。")
            return
        
        # UIの無効化
        self.convert_button.config(state='disabled')
        self.progress['value'] = 0

        # 別スレッドで変換処理を実行
        thread = threading.Thread(target=self.perform_conversion)
        thread.daemon = True
        thread.start()
    
    def perform_conversion(self):
        """実際の変換処理"""
        try:
            start_time = datetime.now()
            self.report_data = []
            
            self.log_message("=" * 80)
            self.log_message(f"改行コード変換処理開始: {start_time.strftime('%Y-%m-%d %H:%M:%S')}")
            self.log_message(f"対象ディレクトリ: {self.target_path.get()}")

            # 変換設定の表示
            mode_desc = "自動検出→指定形式" if self.conversion_mode.get() == "auto_to_specified" else "指定形式→指定形式"
            self.log_message(f"変換モード: {mode_desc}")
            
            if self.conversion_mode.get() == "specified_to_specified":
                input_type = getattr(LineEndingType, self.input_format.get())
                self.log_message(f"入力形式: {input_type.display_name} ({input_type.description})")
            
            output_type = getattr(LineEndingType, self.output_format.get())
            self.log_message(f"出力形式: {output_type.display_name} ({output_type.description})")

            # ファイルタイプの表示
            file_type = self.file_type.get()
            if file_type == "cs":
                type_desc = "C#ファイル (*.cs, *.csproj, *.sln)"
            elif file_type == "dockerfile":
                type_desc = "Dockerfile"
            else:
                type_desc = "全てのテキストファイル"
            self.log_message(f"対象ファイルタイプ: {type_desc}")
            self.log_message("=" * 80)

            # 対象ファイルを検索
            target_files = self.find_target_files(self.target_path.get())
            self.log_message(f"検出されたファイル数: {len(target_files)}")
            self.log_message("")

            if not target_files:
                self.log_message("対象となるファイルが見つかりませんでした。")
                return
            
            # 統計情報
            stats = {
                'total_files': len(target_files),
                'converted_files': 0,
                'skipped_files': 0,
                'error_files': 0,
                'total_lines_converted': 0,
                'total_backup_files': 0
            }

            # プログレスバーの最大値を設定
            self.root.after(0, lambda: self.progress.config(maximum=len(target_files)))

            # 各ファイルを処理
            for i, file_path in enumerate(target_files, 1):
                relative_path = os.path.relpath(file_path, self.target_path.get())
                self.log_message(f"[{i}/{len(target_files)}] 処理中: {relative_path}")

                # プログレスバーを更新
                self.root.after(0, lambda val=i: self.progress.config(value=val))

                result = self.analyze_and_convert_file(file_path)
                
                if result['success']:
                    if result['converted']:
                        stats['converted_files'] += 1
                        converted_lines = sum(result['line_counts'].values())
                        stats['total_lines_converted'] += converted_lines
                        if result.get('backup_path'):
                            stats['total_backup_files'] += 1
                        
                        self.log_message(f"  ✓ {result['message']} - {converted_lines} 行")
                        if self.show_detection_info.get() and result.get('line_counts'):
                            self.log_message(f"    検出: CRLF:{result['line_counts'].get(LineEndingType.CRLF, 0)} "
                                           f"LF:{result['line_counts'].get(LineEndingType.LF, 0)} "
                                           f"CR:{result['line_counts'].get(LineEndingType.CR, 0)}")
                        if result.get('backup_path'):
                            backup_name = os.path.basename(result['backup_path'])
                            self.log_message(f"    📁 バックアップ: {backup_name}")
                    else:
                        stats['skipped_files'] += 1
                        self.log_message(f"  - スキップ - {result['message']}")
                        if self.show_detection_info.get() and result.get('line_counts'):
                            self.log_message(f"    検出: CRLF:{result['line_counts'].get(LineEndingType.CRLF, 0)} "
                                           f"LF:{result['line_counts'].get(LineEndingType.LF, 0)} "
                                           f"CR:{result['line_counts'].get(LineEndingType.CR, 0)}")
                    
                    # レポートデータに追加
                    self.report_data.append({
                        'file_path': relative_path,
                        'status': 'converted' if result['converted'] else 'skipped',
                        'from_type': result.get('from_type').display_name if result.get('from_type') else 'N/A',
                        'to_type': result.get('to_type').display_name if result.get('to_type') else 'N/A',
                        'lines_converted': sum(result.get('line_counts', {}).values()),
                        'backup_created': bool(result.get('backup_path')),
                        'message': result['message']
                    })
                else:
                    stats['error_files'] += 1
                    self.log_message(f"  ✗ エラー: {result['error']}")
                    
                    self.report_data.append({
                        'file_path': relative_path,
                        'status': 'error',
                        'from_type': 'N/A',
                        'to_type': 'N/A',
                        'lines_converted': 0,
                        'backup_created': False,
                        'message': result['error']
                    })
                
                self.log_message("")
            
            # 処理結果サマリー
            end_time = datetime.now()
            duration = end_time - start_time
            
            self.log_message("=" * 80)
            self.log_message("処理完了サマリー")
            self.log_message("=" * 80)
            self.log_message(f"処理時間: {duration.total_seconds():.2f} 秒")
            self.log_message(f"対象ファイル数: {stats['total_files']}")
            self.log_message(f"変換済みファイル: {stats['converted_files']}")
            self.log_message(f"スキップファイル: {stats['skipped_files']}")
            self.log_message(f"エラーファイル: {stats['error_files']}")
            self.log_message(f"変換された行数: {stats['total_lines_converted']}")
            self.log_message(f"作成されたバックアップ: {stats['total_backup_files']}")
            self.log_message("")
            
            if stats['error_files'] == 0:
                self.log_message("🎉 全てのファイルが正常に処理されました！")
            else:
                self.log_message(f"⚠️  {stats['error_files']} 個のファイルでエラーが発生しました。")
            
            self.log_message("=" * 80)
            
        except Exception as e:
            self.log_message(f"予期しないエラーが発生しました: {str(e)}")
        
        finally:
            # UIの復元
            self.root.after(0, self.conversion_finished)
    
    def conversion_finished(self):
        """変換処理完了後の処理"""
        self.progress['value'] = self.progress['maximum']
        self.convert_button.config(state='normal')
        messagebox.showinfo("完了", "変換処理が完了しました。")
    
    def save_report(self):
        """レポートをファイルに保存"""
        if not self.report_data:
            messagebox.showwarning("警告", "保存するレポートデータがありません。")
            return
        
        file_path = filedialog.asksaveasfilename(
            title="レポートを保存",
            defaultextension=".txt",
            filetypes=[("テキストファイル", "*.txt"), ("CSVファイル", "*.csv"), ("全てのファイル", "*.*")]
        )
        
        if not file_path:
            return
        
        try:
            if file_path.endswith('.csv'):
                self.save_csv_report(file_path)
            else:
                self.save_text_report(file_path)
            
            messagebox.showinfo("成功", f"レポートを保存しました:\n{file_path}")
        except Exception as e:
            messagebox.showerror("エラー", f"レポートの保存に失敗しました:\n{str(e)}")
    
    def save_text_report(self, file_path):
        """テキスト形式でレポートを保存"""
        with open(file_path, 'w', encoding='utf-8') as f:
            f.write("改行コード変換レポート（拡張版）\n")
            f.write("=" * 50 + "\n")
            f.write(f"生成日時: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")
            f.write(f"対象ディレクトリ: {self.target_path.get()}\n")
            f.write(f"変換モード: {self.conversion_mode.get()}\n")
            f.write(f"出力形式: {self.output_format.get()}\n")
            f.write("\n")
            
            # 統計情報
            total_files = len(self.report_data)
            converted_files = sum(1 for item in self.report_data if item['status'] == 'converted')
            skipped_files = sum(1 for item in self.report_data if item['status'] == 'skipped')
            error_files = sum(1 for item in self.report_data if item['status'] == 'error')
            total_lines = sum(item['lines_converted'] for item in self.report_data)
            
            f.write("統計情報:\n")
            f.write(f"  総ファイル数: {total_files}\n")
            f.write(f"  変換ファイル: {converted_files}\n")
            f.write(f"  スキップファイル: {skipped_files}\n")
            f.write(f"  エラーファイル: {error_files}\n")
            f.write(f"  変換行数: {total_lines}\n")
            f.write("\n")
            
            # 詳細情報
            f.write("詳細情報:\n")
            f.write("-" * 50 + "\n")
            for item in self.report_data:
                f.write(f"ファイル: {item['file_path']}\n")
                f.write(f"  ステータス: {item['status']}\n")
                f.write(f"  変換: {item['from_type']} → {item['to_type']}\n")
                f.write(f"  変換行数: {item['lines_converted']}\n")
                f.write(f"  バックアップ作成: {'はい' if item['backup_created'] else 'いいえ'}\n")
                f.write(f"  メッセージ: {item['message']}\n")
                f.write("\n")
    
    def save_csv_report(self, file_path):
        """CSV形式でレポートを保存"""
        import csv
        
        with open(file_path, 'w', newline='', encoding='utf-8') as f:
            writer = csv.writer(f)
            
            # ヘッダー
            writer.writerow([
                'ファイルパス', 'ステータス', '変換前形式', '変換後形式', 
                '変換行数', 'バックアップ作成', 'メッセージ'
            ])
            
            # データ
            for item in self.report_data:
                writer.writerow([
                    item['file_path'],
                    item['status'],
                    item['from_type'],
                    item['to_type'],
                    item['lines_converted'],
                    'はい' if item['backup_created'] else 'いいえ',
                    item['message']
                ])

def main():
    """メイン関数"""
    root = tk.Tk()
    LineEndingConverterEnhanced(root)
    root.mainloop()

if __name__ == "__main__":
    main()
