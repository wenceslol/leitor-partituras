import tkinter as tk
from tkinter import ttk, scrolledtext
import threading
import time
import random
import re
import pynput
from pynput.keyboard import Key, Controller, Listener

class PianoPlayer:
    def __init__(self):
        self.root = tk.Tk()
        self.root.title("Piano Sheet Music Player")
        self.root.geometry("800x600")
        
        # Controlador de teclado
        self.keyboard = Controller()
        
        # Variáveis de controle
        self.is_playing = False
        self.is_paused = False
        self.current_position = 0
        self.bpm = 94
        self.base_pause = 130  # pausa base para "|"
        self.note_speed = 120  # velociosidade entre notas individuais
        self.sheet_music = ""
        self.parsed_notes = []
        self.play_thread = None
        self.hotkey_listener = None
        
        self.setup_ui()
        self.setup_hotkeys()
        
    def setup_ui(self):
        # Frame principal
        main_frame = ttk.Frame(self.root, padding="10")
        main_frame.grid(row=0, column=0, sticky=(tk.W, tk.E, tk.N, tk.S))
        
        # Configuração de BPM e Delay
        controls_frame = ttk.Frame(main_frame)
        controls_frame.grid(row=0, column=0, columnspan=3, sticky=(tk.W, tk.E), pady=5)
        
        # BPM
        ttk.Label(controls_frame, text="BPM:").grid(row=0, column=0, sticky=tk.W, padx=(0, 5))
        self.bpm_var = tk.StringVar(value="94")
        bpm_spinbox = ttk.Spinbox(controls_frame, from_=60, to=200, width=10, 
                                 textvariable=self.bpm_var, command=self.update_bpm)
        bpm_spinbox.grid(row=0, column=1, padx=(0, 20))
        
        # Delay das pausas "|"
        ttk.Label(controls_frame, text="Delay Pausa | (ms):").grid(row=0, column=2, sticky=tk.W, padx=(0, 5))
        self.pause_delay_var = tk.StringVar(value="500")
        pause_spinbox = ttk.Spinbox(controls_frame, from_=100, to=2000, width=10,
                                   textvariable=self.pause_delay_var, command=self.update_pause_delay)
        pause_spinbox.grid(row=0, column=3)
        
        # Área de texto para partitura
        ttk.Label(main_frame, text="Partitura:").grid(row=1, column=0, sticky=tk.W, pady=5)
        
        self.sheet_text = scrolledtext.ScrolledText(main_frame, width=80, height=15, wrap=tk.WORD)
        self.sheet_text.grid(row=2, column=0, columnspan=3, pady=5, sticky=(tk.W, tk.E, tk.N, tk.S))
        
        # Partitura de exemplo com nova semântica
        example_sheet = """
u i o s| o s d
f s o g s o y t
[qrsf] d f j| j f d
[waf] d f k| [tk] [yf] [od]
[od] s d h| h d s
[eya] s d h [wt] d| |
[esf] d f j u j f d
[wyaf] d f k| k [ol] h
[yz] l k l| [ok] [ph] [ad]
[sz] x| x a| zzzz
[4sf]8[9d]w[rf]w[9j]tw9[rj]w[9f]w[9d]8
[5af]8[9d]w[rf]w[9k]tw9[rk]w[9f]w[9d]8
[3od]8[9s]w[rd]w[9h]tw9[rh]w[9d]w[9s]8
[6oa]8[9s]w[rd]w[9h]tw9[rd]w9w98
[4sf]8[9d]w[rf]w[9j]tw9[rj]w[9f]w[9d]8
[5af]8[9d]w[rf]w[9k]tw9[rk]w[9l]w[9h]8
[3hz]8[9l]w[rk]w[9l]tw9[rk]w[9h]w[9d]8
[6dz]8[9x]wrw[9x]tw9rw9w98
[468etu]|||
[579wru]|||
[379wry]|||
[580wtu]|  |[80wtuo]|  |
[48qtip]|  |4|  |
[59wyoa]|  |5|  |
[379ryo]|  |[59wyod]|  |
[60wupf]|  |[58w]|  |
[qpsf]tyoaoysoyaoyoyt
[woaf]tyoaoysoyaoyoyt
[0oad]tyoaoysoyaoyoyt
[eosf]tyoaoys[oadh]yaoyoyt
[qpsj]tyoaoysoyaoyoyt
[wadhk]tyoaoysoyaoyoyt
[0oafh]tyoaoys[odhkz]yaoyoyt
[efjlx]tyoaoys[ohlxv]yaoyoyt
[qfx]t[ydz]o[afx]o[yjb]soy[ajb]o[yfx]o[ydz]t
[wfx]t[ydz]o[afx]o[ykn]soy[akn]o[yfx]o[ydz]t
[0dz]t[ysl]o[adz]o[yhv]soy[ahv]o[ydz]o[ysl]t
[eak]t[ysl]o[adz]o[yhv]soy[adz]oyoyt
[qfx]t[ydz]o[afx]o[yjb]soy[ajb]o[yfx]o[ydz]t
[wfx]t[ydz]o[afx]o[ykn]soy[akn]o[ylm]o[yhv]t
[0z]t[ylm]o[akn]o[ylm]soy[akn]o[yhv]o[ydz]t
[ez]t[yx]oao[yx]s[ojb]y[akn]o[yhv]o[ydz]t
[4upsf]8[9yd]w[ruf]w[9psfj]tw9[rpsfj]w[9uf]w[9yd]8
[5uoaf]8[9yd]w[ruf]w[9adhk]tw9[radhk]w[9uf]w[9yd]8
[3yoad]8[9ts]w[ryd]w[9oafh]tw9[roafh]w[9yd]w[9ts]8
[6ryoa]8[9ts]w[ryd]w[9osfh]tw9[ryd]w9w98
[4upsf]8[9yd]w[ruf]w[9psfj]tw9[rpsfj]w[9uf]w[9yd]8
[5uoaf]8[9yd]w[ruf]w[9adhk]tw9[radhk]w[9sl]w[9oh]8
[3dhkz]8[9sl]w[rak]w[9sfhl]tw9[rak]w[9oh]w[9yd]8
[6dhkz]8[9fjlx]wrw[9fjlx]tw9rw[9dhkz][wdhkz][9dhkz][8dhkz]
[4qr]tyoaoy[sf]oyaoyoyt
[5wr]tyoaoy[sf]oyaoyoyt
[3wr]tyoaoy[sd]oyaoyoyt
[6wr]tyoaoy[sf][5o]yaoyoyt
[qr]tyoaoysoyaoyoyt
[wr]tyoaoysoyaoyoyt
[0r]tyoaoysoyaoyoyt
[er]tyoaoysoyaoyoyt
"""
        self.sheet_text.insert('1.0', example_sheet)
        
        # Botões de controle
        button_frame = ttk.Frame(main_frame)
        button_frame.grid(row=3, column=0, columnspan=3, pady=10)
        
        self.play_button = ttk.Button(button_frame, text="Iniciar", command=self.start_playing)
        self.play_button.pack(side=tk.LEFT, padx=5)
        
        self.pause_button = ttk.Button(button_frame, text="Pausar", command=self.pause_playing, state=tk.DISABLED)
        self.pause_button.pack(side=tk.LEFT, padx=5)
        
        self.stop_button = ttk.Button(button_frame, text="Parar/Reiniciar", command=self.stop_playing, state=tk.DISABLED)
        self.stop_button.pack(side=tk.LEFT, padx=5)
        
        # Indicador de progresso
        self.progress_label = ttk.Label(main_frame, text="Pronto para tocar")
        self.progress_label.grid(row=4, column=0, columnspan=3, pady=5)
        
        # Instruções de teclas de atalho
        hotkey_frame = ttk.LabelFrame(main_frame, text="Teclas de Atalho", padding="5")
        hotkey_frame.grid(row=5, column=0, columnspan=3, pady=10, sticky=(tk.W, tk.E))
        
        instructions = [
            "CTRL ESQUERDO - Iniciar/Retomar reprodução",
            "CTRL DIREITO - Pausar reprodução", 
            "SHIFT ESQUERDO - Parar/Reiniciar reprodução",
            "SHIFT DIREITO - Parada de emergência"
        ]
        
        for i, instruction in enumerate(instructions):
            ttk.Label(hotkey_frame, text=instruction).grid(row=i//2, column=i%2, sticky=tk.W, padx=10, pady=2)
        
        # Configurar redimensionamento
        self.root.columnconfigure(0, weight=1)
        self.root.rowconfigure(0, weight=1)
        main_frame.columnconfigure(0, weight=1)
        main_frame.rowconfigure(2, weight=1)
    
    def setup_hotkeys(self):
        """Configura as teclas de atalho globais"""
        def on_press(key):
            try:
                # CTRL ESQUERDO - Iniciar/Retomar
                if key == Key.ctrl_l:
                    self.root.after(0, self.start_playing)
                # CTRL DIREITO - Pausar
                elif key == Key.ctrl_r:
                    self.root.after(0, self.pause_playing)
                # SHIFT ESQUERDO - Parar/Reiniciar
                elif key == Key.shift_l:
                    self.root.after(0, self.stop_playing)
                # SHIFT DIREITO - Parada de emergência
                elif key == Key.shift_r:
                    self.root.after(0, self.emergency_stop)
            except AttributeError:
                # Ignorar teclas que não conseguimos identificar
                pass
        
        # Iniciar listener das teclas em thread separada
        self.hotkey_listener = Listener(on_press=on_press)
        self.hotkey_listener.daemon = True
        self.hotkey_listener.start()
    
    def emergency_stop(self):
        """Parada de emergência - para tudo imediatamente"""
        self.is_playing = False
        self.is_paused = False
        self.current_position = 0
        
        self.play_button.config(state=tk.NORMAL, text="Iniciar")
        self.pause_button.config(state=tk.DISABLED)
        self.stop_button.config(state=tk.DISABLED)
        
        self.progress_label.config(text="PARADA DE EMERGÊNCIA - Pronto para tocar")
        
        # Forçar liberação de teclas pressionadas
        try:
            # Soltar todas as teclas comuns que podem estar pressionadas
            common_keys = 'abcdefghijklmnopqrstuvwxyz0123456789'
            for key in common_keys:
                try:
                    self.keyboard.release(key)
                except:
                    pass
        except:
            pass
        
    def update_bpm(self):
        """Atualiza o BPM"""
        try:
            self.bpm = int(self.bpm_var.get())
        except ValueError:
            self.bpm = 120
            self.bpm_var.set("120")
    
    def update_base_pause(self):
        """Atualiza a pausa base"""
        try:
            self.base_pause = int(self.pause_delay_var.get())
        except ValueError:
            self.base_pause = 300
            self.pause_delay_var.set("300")

    def update_pause_delay(self):
        """Mantém compatibilidade com o command do Spinbox (alias)."""
        return self.update_base_pause()
    
    
    def parse_sheet_music(self, sheet_music):
        """Parsing baseado na nova semântica definida"""
        paragraphs = sheet_music.split('\n')
        all_notes = []

        for para_idx, paragraph in enumerate(paragraphs):
            if para_idx > 0:
                all_notes.append(('note', self.bpm*1000))

            lines = paragraph.strip().split('\n')
            for line in lines:
                line_notes = self.parse_line(line.strip())
                all_notes.extend(line_notes)

        return all_notes

    def parse_line(self, line):
        """Processa uma linha da partitura com semântica nova"""
        notes = []
        i = 0

        while i < len(line):
            char = line[i]

            if char == '[':
                end = line.find(']', i)
                if end != -1:
                    content = line[i+1:end]
                    if ' ' in content:
                        # [a s d f] -> fast sequence
                        notes.append(('fast_sequence', content.split()))
                    else:
                        # [asdf] -> chord
                        notes.append(('chord', content))
                    i = end + 1
                else:
                    i += 1

            elif char == '|':
                # contar pipes
                pipe_count = 0
                while i < len(line) and line[i] == '|':
                    pipe_count += 1
                    i += 1
                # contar espaços depois do último pipe
                space_count = 0
                while i < len(line) and line[i] == ' ':
                    space_count += 1
                    i += 1
                if pipe_count == 1 and space_count == 0:
                    notes.append(('pipe_pause', self.base_pause))
                elif pipe_count == 1 and space_count == 1:
                    notes.append(('long_pipe_pause', int(self.base_pause)))
                    print("long_pipe_pause")
                elif pipe_count == 1 and space_count >= 2:
                    notes.append(('longer_pipe_pause', int(self.base_pause * space_count * 0.75)))
                    print("longer_pipe_pause")
                elif pipe_count >= 2:
                    notes.append(('extra_long_pipe_pause', int((self.base_pause * pipe_count * 1.7) + (self.base_pause * space_count))))
                    print("extra_long_pipe_pause")
                continue

            elif char.isalnum():
                seq = ""
                while i < len(line) and line[i].isalnum():
                    seq += line[i]
                    i += 1
                if len(seq) == 1:
                    notes.append(('note', seq))
                else:
                    notes.append(('sequence', seq))

            elif char == ' ':
                # espaço simples entre notas -> short pause
                notes.append(('short_pause', self.note_speed))
                i += 1
            else:
                i += 1

        return notes

    def calculate_note_duration(self):
        """Calcula a duração de cada nota baseada no BPM"""
        # Assumindo que cada nota é uma semicolcheia (1/16 de uma nota inteira)
        # 60000ms por minuto / BPM / 4 (4 batidas por compasso) / 4 (4 semicolcheias por batida)
        return (60000 / self.bpm) / 4
    
    def play_note(self, note):
        """Simula o pressionamento de uma tecla"""
        try:
            self.keyboard.press(note)
            time.sleep(0.05)  # Pequeno delay para simular pressionamento
            self.keyboard.release(note)
        except:
            pass  # Ignorar erros de teclas inválidas
    
    def play_chord(self, chord):
        """Simula o pressionamento de múltiplas teclas simultaneamente"""
        # Pressionar todas as teclas do acorde
        pressed_keys = []
        for note in chord:
            try:
                self.keyboard.press(note)
                pressed_keys.append(note)
            except:
                pass
        
        time.sleep(0.05)  # Manter pressionado por um tempo
        
        # Soltar todas as teclas
        for note in pressed_keys:
            try:
                self.keyboard.release(note)
            except:
                pass
    
    def play_music(self):
        """Thread principal para tocar a música com nova lógica"""
        # Delay de 1 segundo antes de começar
        self.root.after(0, lambda: self.progress_label.config(text="Iniciando em 1 segundo..."))
        time.sleep(1.0)
        
        # Verificar se ainda está tocando após o delay
        if not self.is_playing:
            return
        
        while self.current_position < len(self.parsed_notes) and self.is_playing:
            # Verificar se está pausado
            while self.is_paused and self.is_playing:
                time.sleep(0.1)
            
            if not self.is_playing:
                break
            
            element = self.parsed_notes[self.current_position]
            
            # Atualizar progresso na interface
            self.root.after(0, self.update_progress, self.current_position + 1, len(self.parsed_notes))
            
            # Processar diferentes tipos de elementos
            if isinstance(element, tuple):
                element_type, element_value = element
                
                if element_type == 'note':
                    # Nota individual
                    self.play_note(element_value)
                    time.sleep(self.note_speed / 1000 * random.uniform(0.9, 1.1))
                    
                elif element_type == 'chord':
                    # Acorde simultâneo [asdf]
                    self.play_chord(element_value)
                    time.sleep(self.note_speed / 1000 * random.uniform(0.9, 1.05))
                    
                elif element_type == 'sequence':
                    # Sequência rápida asdf
                    self.play_sequence(element_value, self.note_speed * random.uniform(0.9, 1))
                    
                elif element_type == 'fast_sequence':
                    # Sequência máxima velocidade [a s d f]
                    self.play_sequence(element_value, 100)  # 30ms entre notas
                    
                elif element_type == 'short_pause':
                    # Pausa curta entre notas separadas por espaço
                    time.sleep(element_value / 1000)
                    
                elif element_type == 'space_pause':
                    # Pausa proporcional aos espaços extras
                    time.sleep(element_value / 1000)
                    
                elif element_type == 'pipe_pause':
                    # Pausa dos pipes |
                    time.sleep(element_value / 1000)

                elif element_type == 'long_pipe_pause':
                    # Pausa dos pipes |
                    time.sleep(element_value / 1000)

                elif element_type == 'longer_pipe_pause':
                    # Pausa dos pipes |
                    time.sleep(element_value / 1000)

                elif element_type == 'extra_long_pipe_pause':
                    # Pausa dos pipes |
                    time.sleep(element_value / 1000)
                    
                elif element_type == 'extended_pause':
                    # Pausa estendida entre parágrafos
                    time.sleep(element_value / 1000)
            
            self.current_position += 1
        
        # Música terminou
        if self.current_position >= len(self.parsed_notes):
            self.current_position = 0
        
        self.root.after(0, self.music_finished)
    
    def play_sequence(self, notes, delay_ms):
        """Toca uma sequência de notas com delay específico"""
        if isinstance(notes, str):
            # String de notas como "asdf"
            for note in notes:
                if not self.is_playing or self.is_paused:
                    break
                self.play_note(note)
                time.sleep(delay_ms / 1000)
        elif isinstance(notes, list):
            # Lista de notas como ['a', 's', 'd', 'f']
            for note in notes:
                if not self.is_playing or self.is_paused:
                    break
                self.play_note(note)
                time.sleep(delay_ms / 1000)
    
    def update_progress(self, current, total):
        """Atualiza o indicador de progresso"""
        if total > 0:
            percentage = (current / total) * 100
            self.progress_label.config(text=f"Tocando: {current}/{total} ({percentage:.1f}%)")
        else:
            self.progress_label.config(text="Pronto para tocar")
    
    def music_finished(self):
        """Chamado quando a música termina"""
        self.is_playing = False
        self.is_paused = False
        
        self.play_button.config(state=tk.NORMAL, text="Iniciar")
        self.pause_button.config(state=tk.DISABLED)
        self.stop_button.config(state=tk.DISABLED)
        
        if self.current_position >= len(self.parsed_notes):
            self.progress_label.config(text="Música finalizada")
        else:
            self.progress_label.config(text="Música parada")
    
    def start_playing(self):
        """Inicia ou retoma a reprodução"""
        if not self.is_playing:
            # Obter partitura do texto
            self.sheet_music = self.sheet_text.get('1.0', tk.END).strip()
            
            if not self.sheet_music:
                self.progress_label.config(text="Erro: Partitura vazia")
                return
            
            # Atualizar BPM e configurações
            self.update_bpm()
            self.update_base_pause()
            
            
            # Parse da partitura
            self.parsed_notes = self.parse_sheet_music(self.sheet_music)
            
            if not self.parsed_notes:
                self.progress_label.config(text="Erro: Nenhuma nota encontrada")
                return
            
            # Iniciar reprodução
            self.is_playing = True
            self.is_paused = False
            
            self.play_button.config(state=tk.DISABLED)
            self.pause_button.config(state=tk.NORMAL)
            self.stop_button.config(state=tk.NORMAL)
            
            # Iniciar thread de reprodução
            self.play_thread = threading.Thread(target=self.play_music, daemon=True)
            self.play_thread.start()
            
        elif self.is_paused:
            # Retomar reprodução
            self.is_paused = False
            self.play_button.config(text="Iniciar", state=tk.DISABLED)
            self.pause_button.config(state=tk.NORMAL)
    
    def pause_playing(self):
        """Pausa a reprodução"""
        if self.is_playing and not self.is_paused:
            self.is_paused = True
            self.play_button.config(text="Retomar", state=tk.NORMAL)
            self.pause_button.config(state=tk.DISABLED)
            self.progress_label.config(text="Pausado")
    
    def stop_playing(self):
        """Para e reinicia a reprodução"""
        self.is_playing = False
        self.is_paused = False
        self.current_position = 0
        
        self.play_button.config(state=tk.NORMAL, text="Iniciar")
        self.pause_button.config(state=tk.DISABLED)
        self.stop_button.config(state=tk.DISABLED)
        
        self.progress_label.config(text="Pronto para tocar")
    
    def run(self):
        """Inicia a aplicação"""
        try:
            self.root.protocol("WM_DELETE_WINDOW", self.on_closing)
            self.root.mainloop()
        except Exception as e:
            print(f"Erro durante execução: {e}")
        finally:
            self.cleanup()
    
    def on_closing(self):
        """Chamado quando a janela é fechada"""
        self.cleanup()
        self.root.destroy()
    
    def cleanup(self):
        """Limpa recursos antes de fechar"""
        self.is_playing = False
        self.is_paused = False
        
        # Parar listener de teclas
        if self.hotkey_listener:
            try:
                self.hotkey_listener.stop()
            except:
                pass

def main():
    """Função principal"""
    try:
        app = PianoPlayer()
        print("Piano Sheet Music Player iniciado!")
        print("Nova Semântica:")
        print("- [asdf]: Notas simultâneas")
        print("- [a s d f]: Sequência na velocidade máxima")
        print("- asdf: Notas rápidas em sequência")
        print("- a s d f: Notas com pausas curtas")
        print("- [as][df]: Acordes com pausa curta")
        print("- as|df: Pausa normal")
        print("- as| df: Pausa longa (espaço extra)")
        print("- as | df: Pausa muito longa (2 espaços)")
        print("- Parágrafo: Pausa estendida")
        print("- Configure BPM, Pausa Base e Velocidade das Notas")
        print("- Use CTRL/SHIFT esquerdo/direito para controlar por teclado")
        app.run()
    except ImportError as e:
        print("Erro: Biblioteca pynput não encontrada.")
        print("Para instalar: pip install pynput")
        print("Em alguns sistemas pode ser necessário: pip install pynput==1.7.6")
    except Exception as e:
        print(f"Erro inesperado: {e}")

if __name__ == "__main__":
    main()