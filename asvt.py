import pygame
import sys
import math

pygame.init()

WIDTH, HEIGHT = 2880, 1800
BG_COLOR = (248, 250, 252)
GATE_COLORS = {
    'AND': (59, 130, 246),
    'OR': (16, 185, 129),
    'NOT': (239, 68, 68),
    'NAND': (139, 92, 246),
    'NOR': (245, 158, 11),
    'XOR': (14, 165, 233),
    'INPUT': (34, 197, 94),
    'OUTPUT': (249, 115, 22)
}

ACCENT_COLOR = (59, 130, 246)
PANEL_COLOR = (255, 255, 255)
TEXT_COLOR = (30, 41, 59)
HIGHLIGHT_COLOR = (249, 115, 22)
SHADOW_COLOR = (100, 116, 139, 50)
BORDER_COLOR = (226, 232, 240)

class Gate:
    def __init__(self, gate_type, x, y):
        self.type = gate_type
        self.x = x
        self.y = y
        self.width = 160
        self.height = 100
        self.inputs = [None, None]
        self.output = None
        self.dragging = False
        self.connected_to = []
        self.selected = False
        self.id = id(self)  # Уникальный идентификатор
        
    def draw(self, screen, font):
        # Рисуем тень
        shadow_rect = pygame.Rect(self.x + 8, self.y + 8, self.width, self.height)
        pygame.draw.rect(screen, SHADOW_COLOR, shadow_rect, 0, 16)
        
        # Рисуем основную форму
        color = GATE_COLORS.get(self.type, (148, 163, 184))
        
        # Если элемент выделен, рисуем рамку выделения
        if self.selected:
            pygame.draw.rect(screen, HIGHLIGHT_COLOR, 
                           (self.x-6, self.y-6, self.width+12, self.height+12), 0, 20)
            pygame.draw.rect(screen, HIGHLIGHT_COLOR, 
                           (self.x-6, self.y-6, self.width+12, self.height+12), 4, 20)
        
        # Основной прямоугольник
        pygame.draw.rect(screen, color, (self.x, self.y, self.width, self.height), 0, 12)
        pygame.draw.rect(screen, BORDER_COLOR, (self.x, self.y, self.width, self.height), 2, 12)
        
        # Градиентный эффект
        gradient = pygame.Surface((self.width, 30), pygame.SRCALPHA)
        gradient.fill((255, 255, 255, 30))
        screen.blit(gradient, (self.x, self.y))
        
        # Текст типа вентиля
        text = font.render(self.type, True, (255, 255, 255))
        text_rect = text.get_rect(center=(self.x + self.width//2, self.y + self.height//2 - 8))
        screen.blit(text, text_rect)
        
        # Входные коннекторы
        if self.type != "INPUT":
            for i, y_offset in enumerate([self.y + 25, self.y + self.height - 25]):
                if self.type == "NOT" and i == 1:
                    continue
                # Коннектор с градиентом
                pygame.draw.circle(screen, (239, 68, 68), (self.x, y_offset), 10)
                pygame.draw.circle(screen, (255, 255, 255), (self.x, y_offset), 6)
        
        # Выходной коннектор
        if self.type != "OUTPUT":
            pygame.draw.circle(screen, (59, 130, 246), (self.x + self.width, self.y + self.height//2), 10)
            pygame.draw.circle(screen, (255, 255, 255), (self.x + self.width, self.y + self.height//2), 6)
        
        # Отображаем значения
        if self.output is not None:
            value_color = (34, 197, 94) if self.output else (239, 68, 68)
            value_text = "1" if self.output else "0"
            val_surf = font.render(value_text, True, value_color)
            
            # Создаем красивый бейдж для значения
            badge_size = 40
            badge_x, badge_y = 0, 0
            
            if self.type == "INPUT":
                badge_x, badge_y = self.x - 50, self.y + self.height//2 - 20
            elif self.type == "OUTPUT":
                badge_x, badge_y = self.x + self.width + 10, self.y + self.height//2 - 20
            else:
                badge_x, badge_y = self.x + self.width//2 - 20, self.y - 50
            
            # Рисуем бейдж
            pygame.draw.rect(screen, value_color, (badge_x, badge_y, badge_size, badge_size), 0, 10)
            pygame.draw.rect(screen, BORDER_COLOR, (badge_x, badge_y, badge_size, badge_size), 2, 10)
            
            # Текст в бейдже
            val_rect = val_surf.get_rect(center=(badge_x + badge_size//2, badge_y + badge_size//2))
            screen.blit(val_surf, val_rect)
    
    def is_clicked(self, pos):
        return (self.x <= pos[0] <= self.x + self.width and 
                self.y <= pos[1] <= self.y + self.height)
    
    def get_input_connector(self, index):
        if self.type == "NOT":
            return (self.x, self.y + self.height//2)
        else:
            y_pos = self.y + 25 if index == 0 else self.y + self.height - 25
            return (self.x, y_pos)
    
    def get_output_connector(self):
        return (self.x + self.width, self.y + self.height//2)
    
    def get_name(self):
        return f"{self.type}_{self.id}"

class LogicGateSimulator:
    def __init__(self):
        # Запуск в полноэкранном режиме
        self.screen = pygame.display.set_mode((WIDTH, HEIGHT), pygame.FULLSCREEN)
        pygame.display.set_caption("Logic Gate Simulator - macOS Edition")
        self.clock = pygame.time.Clock()
        
        # Шрифты для высокого разрешения
        self.font = pygame.font.SysFont('Arial', 32)
        self.small_font = pygame.font.SysFont('Arial', 28)
        self.title_font = pygame.font.SysFont('Arial', 48, bold=True)
        self.mono_font = pygame.font.SysFont('Courier New', 30)
        
        self.gates = []
        self.connections = []
        self.selected_gate = None
        self.connecting_mode = False
        self.connection_start = None
        self.connection_start_pos = None
        self.menu_open = False
        self.current_tool = None
        
        # Создаем несколько примеров вентилей
        self.create_example()
    
    def create_example(self):
        # Пример: полусумматор
        input_a = Gate("INPUT", 300, 400)
        input_b = Gate("INPUT", 300, 600)
        xor_gate = Gate("XOR", 600, 400)
        and_gate = Gate("AND", 600, 600)
        sum_out = Gate("OUTPUT", 900, 400)
        carry_out = Gate("OUTPUT", 900, 600)
        
        input_a.output = False
        input_b.output = False
        
        self.gates = [input_a, input_b, xor_gate, and_gate, sum_out, carry_out]
        
        # Соединения
        self.connections = [
            (input_a, xor_gate, 0),
            (input_b, xor_gate, 1),
            (input_a, and_gate, 0),
            (input_b, and_gate, 1),
            (xor_gate, sum_out, 0),
            (and_gate, carry_out, 0)
        ]
        
        self.compute_circuit()
    
    def draw_panels(self):
        # Панель инструментов сверху (современный стиль)
        pygame.draw.rect(self.screen, PANEL_COLOR, (0, 0, WIDTH, 80))
        pygame.draw.line(self.screen, BORDER_COLOR, (0, 80), (WIDTH, 80), 3)
        
        # Заголовок с градиентом
        title = self.title_font.render("Logic Gate Simulator", True, ACCENT_COLOR)
        self.screen.blit(title, (40, 20))
        
        # Правая панель с закругленными углами
        panel_rect = pygame.Rect(WIDTH - 500, 100, 460, HEIGHT - 200)
        pygame.draw.rect(self.screen, PANEL_COLOR, panel_rect, 0, 20)
        pygame.draw.rect(self.screen, BORDER_COLOR, panel_rect, 3, 20)
        
        # Левая панель (список элементов)
        left_panel = pygame.Rect(40, 100, 500, HEIGHT - 200)
        pygame.draw.rect(self.screen, PANEL_COLOR, left_panel, 0, 20)
        pygame.draw.rect(self.screen, BORDER_COLOR, left_panel, 3, 20)
    
    def draw_menu(self):
        menu_x = WIDTH - 480
        menu_y = 140
        
        # Заголовок меню
        title = self.font.render("Gate Library", True, ACCENT_COLOR)
        self.screen.blit(title, (menu_x, menu_y))
        
        # Кнопки вентилей
        gate_types = ["AND", "OR", "NOT", "NAND", "NOR", "XOR", "INPUT", "OUTPUT"]
        button_height = 60
        button_width = 180
        
        for i, gate_type in enumerate(gate_types):
            button_y = menu_y + 80 + i * (button_height + 20)
            color = GATE_COLORS[gate_type]
            
            # Рисуем кнопку с тенью и градиентом
            shadow_rect = pygame.Rect(menu_x + 8, button_y + 8, button_width, button_height)
            pygame.draw.rect(self.screen, SHADOW_COLOR, shadow_rect, 0, 15)
            
            # Основная кнопка
            button_rect = pygame.Rect(menu_x, button_y, button_width, button_height)
            pygame.draw.rect(self.screen, color, button_rect, 0, 12)
            pygame.draw.rect(self.screen, BORDER_COLOR, button_rect, 2, 12)
            
            # Градиентный эффект
            gradient = pygame.Surface((button_width, 20), pygame.SRCALPHA)
            gradient.fill((255, 255, 255, 40))
            self.screen.blit(gradient, (menu_x, button_y))
            
            # Текст кнопки
            text = self.small_font.render(gate_type, True, (255, 255, 255))
            text_rect = text.get_rect(center=(menu_x + button_width//2, button_y + button_height//2))
            self.screen.blit(text, text_rect)
        
        # Кнопка Connect
        connect_button_y = menu_y + 80 + len(gate_types) * (button_height + 20) + 20
        connect_color = (34, 197, 94) if not self.connecting_mode else (239, 68, 68)
        connect_text = "Connect Mode" if not self.connecting_mode else "Connecting..."
        
        # Тень кнопки
        shadow_rect = pygame.Rect(menu_x + 8, connect_button_y + 8, button_width, button_height)
        pygame.draw.rect(self.screen, SHADOW_COLOR, shadow_rect, 0, 15)
        
        # Основная кнопка
        self.connect_rect = pygame.Rect(menu_x, connect_button_y, button_width, button_height)
        pygame.draw.rect(self.screen, connect_color, self.connect_rect, 0, 12)
        pygame.draw.rect(self.screen, BORDER_COLOR, self.connect_rect, 2, 12)
        
        # Текст кнопки
        connect_text_render = self.small_font.render(connect_text, True, (255, 255, 255))
        connect_text_rect = connect_text_render.get_rect(center=(menu_x + button_width//2, connect_button_y + button_height//2))
        self.screen.blit(connect_text_render, connect_text_rect)
        
        # Кнопка Compute
        compute_button_y = connect_button_y + button_height + 20
        compute_color = (59, 130, 246)
        
        # Тень кнопки
        shadow_rect = pygame.Rect(menu_x + 8, compute_button_y + 8, button_width, button_height)
        pygame.draw.rect(self.screen, SHADOW_COLOR, shadow_rect, 0, 15)
        
        # Основная кнопка
        self.compute_rect = pygame.Rect(menu_x, compute_button_y, button_width, button_height)
        pygame.draw.rect(self.screen, compute_color, self.compute_rect, 0, 12)
        pygame.draw.rect(self.screen, BORDER_COLOR, self.compute_rect, 2, 12)
        
        # Текст кнопки
        compute_text_render = self.small_font.render("Compute", True, (255, 255, 255))
        compute_text_rect = compute_text_render.get_rect(center=(menu_x + button_width//2, compute_button_y + button_height//2))
        self.screen.blit(compute_text_render, compute_text_rect)
        
        # Кнопка Reset
        reset_button_y = compute_button_y + button_height + 20
        reset_color = (245, 158, 11)
        
        # Тень кнопки
        shadow_rect = pygame.Rect(menu_x + 8, reset_button_y + 8, button_width, button_height)
        pygame.draw.rect(self.screen, SHADOW_COLOR, shadow_rect, 0, 15)
        
        # Основная кнопка
        self.reset_rect = pygame.Rect(menu_x, reset_button_y, button_width, button_height)
        pygame.draw.rect(self.screen, reset_color, self.reset_rect, 0, 12)
        pygame.draw.rect(self.screen, BORDER_COLOR, self.reset_rect, 2, 12)
        
        # Текст кнопки
        reset_text_render = self.small_font.render("Reset", True, (255, 255, 255))
        reset_text_rect = reset_text_render.get_rect(center=(menu_x + button_width//2, reset_button_y + button_height//2))
        self.screen.blit(reset_text_render, reset_text_rect)
    
    def draw_element_list(self):
        list_x = 80
        list_y = 140
        
        # Заголовок списка
        title = self.font.render("Circuit Elements", True, ACCENT_COLOR)
        self.screen.blit(title, (list_x, list_y))
        
        # Заголовки колонок
        headers = ["Type", "ID", "Value", ""]
        for i, header in enumerate(headers):
            header_text = self.small_font.render(header, True, TEXT_COLOR)
            self.screen.blit(header_text, (list_x + i * 150, list_y + 60))
        
        # Разделительная линия
        pygame.draw.line(self.screen, BORDER_COLOR, (list_x, list_y + 100), (list_x + 450, list_y + 100), 2)
        
        # Список элементов
        y_offset = list_y + 120
        for i, gate in enumerate(self.gates):
            # Выделяем выбранный элемент
            if gate == self.selected_gate:
                highlight_rect = pygame.Rect(list_x - 10, y_offset - 10, 470, 50)
                pygame.draw.rect(self.screen, (239, 246, 255), highlight_rect, 0, 10)
                pygame.draw.rect(self.screen, ACCENT_COLOR, highlight_rect, 2, 10)
            
            # Тип элемента с цветным бейджем
            type_badge = pygame.Rect(list_x, y_offset, 120, 35)
            pygame.draw.rect(self.screen, GATE_COLORS[gate.type], type_badge, 0, 8)
            type_text = self.small_font.render(gate.type, True, (255, 255, 255))
            type_rect = type_text.get_rect(center=type_badge.center)
            self.screen.blit(type_text, type_rect)
            
            # ID элемента
            id_text = self.small_font.render(str(gate.id)[-4:], True, TEXT_COLOR)
            self.screen.blit(id_text, (list_x + 150, y_offset + 5))
            
            # Значение элемента - ВСЕГДА показываем значение
            # Если значение None, показываем "-", иначе 0 или 1
            if gate.output is not None:
                value_text = "1" if gate.output else "0"
                value_color = (34, 197, 94) if gate.output else (239, 68, 68)
            else:
                value_text = "-"
                value_color = (148, 163, 184)
                
            value_render = self.mono_font.render(value_text, True, value_color)
            self.screen.blit(value_render, (list_x + 300, y_offset + 5))
            
            # Кнопка удаления
            delete_rect = pygame.Rect(list_x + 400, y_offset, 40, 40)
            pygame.draw.rect(self.screen, (254, 226, 226), delete_rect, 0, 8)
            pygame.draw.rect(self.screen, (220, 38, 38), delete_rect, 2, 8)
            
            # Знак X на кнопке удаления
            pygame.draw.line(self.screen, (220, 38, 38), 
                           (list_x + 410, y_offset + 10), 
                           (list_x + 430, y_offset + 30), 4)
            pygame.draw.line(self.screen, (220, 38, 38), 
                           (list_x + 430, y_offset + 10), 
                           (list_x + 410, y_offset + 30), 4)
            
            y_offset += 60
    
    def draw_connections(self):
        # Рисуем временное соединение, если оно есть
        if self.connecting_mode and self.connection_start and self.connection_start_pos:
            start_pos = self.connection_start.get_output_connector()
            pygame.draw.line(self.screen, (148, 163, 184), start_pos, self.connection_start_pos, 5)
        
        # Рисуем все постоянные соединения
        for connection in self.connections:
            from_gate, to_gate, input_index = connection
            start_pos = from_gate.get_output_connector()
            end_pos = to_gate.get_input_connector(input_index)
            
            # Цвет линии зависит от значения
            if from_gate.output is True:
                line_color = (34, 197, 94)  # Зеленый для 1
                line_width = 5
            elif from_gate.output is False:
                line_color = (239, 68, 68)  # Красный для 0
                line_width = 5
            else:
                line_color = (148, 163, 184)  # Серый для неопределенного
                line_width = 3
            
            # Рисуем плавную изогнутую линию
            self.draw_smooth_connection(self.screen, start_pos, end_pos, line_color, line_width)
    
    def draw_smooth_connection(self, screen, start, end, color, width):
        # Более плавные кривые Безье
        control_offset = abs(start[0] - end[0]) // 2
        control1 = (start[0] + control_offset, start[1])
        control2 = (end[0] - control_offset, end[1])
        
        steps = 50
        points = []
        for i in range(steps + 1):
            t = i / steps
            # Кубическая кривая Безье
            x = (1-t)**3 * start[0] + 3*(1-t)**2*t * control1[0] + 3*(1-t)*t**2 * control2[0] + t**3 * end[0]
            y = (1-t)**3 * start[1] + 3*(1-t)**2*t * control1[1] + 3*(1-t)*t**2 * control2[1] + t**3 * end[1]
            points.append((x, y))
        
        # Рисуем сглаженную линию
        if len(points) > 1:
            pygame.draw.lines(screen, color, False, points, width)
    
    def compute_circuit(self):
    # Сбрасываем выходы всех элементов (кроме INPUT)
        for gate in self.gates:
            if gate.type != "INPUT":
                gate.output = None
    
    # Вычисляем в несколько проходов пока есть прогресс
        progress = True
        max_passes = 100  # Защита от бесконечного цикла
        passes = 0
    
        while progress and passes < max_passes:
            progress = False
            passes += 1
            
            for gate in self.gates:
                # Пропускаем уже вычисленные элементы
                if gate.output is not None and gate.type != "INPUT":
                    continue
                    
                # Для INPUT элементов значение уже установлено
                if gate.type == "INPUT":
                    progress = True
                    continue
                    
                # Получаем входные значения для этого элемента
                input_values = []
                for i in range(len(gate.inputs)):
                    # Ищем соединение для этого входа
                    input_value = None
                    for conn_from, conn_to, input_idx in self.connections:
                        if conn_to == gate and input_idx == i:
                            if conn_from.output is not None:
                                input_value = conn_from.output
                                break
                    input_values.append(input_value)
                
                # Если все входы готовы (не None), вычисляем выход
                if all(value is not None for value in input_values) or gate.type == "OUTPUT":
                    if gate.type == "AND":
                        gate.output = all(input_values)
                    elif gate.type == "OR":
                        gate.output = any(input_values)
                    elif gate.type == "NOT":
                        gate.output = not input_values[0] if input_values else None
                    elif gate.type == "NAND":
                        gate.output = not all(input_values)
                    elif gate.type == "NOR":
                        gate.output = not any(input_values)
                    elif gate.type == "XOR":
                        if len(input_values) >= 2:
                            gate.output = input_values[0] != input_values[1]
                        else:
                            gate.output = None
                    elif gate.type == "OUTPUT":
                        # OUTPUT просто передает значение со своего входа
                        if input_values:
                            gate.output = input_values[0]
                        else:
                            # Если нет входов, ищем прямое соединение
                            for conn_from, conn_to, input_idx in self.connections:
                                if conn_to == gate:
                                    gate.output = conn_from.output
                                    break
                    
                    if gate.output is not None:
                        progress = True
        
        # Убедимся, что у INPUT элементов есть значения по умолчанию
        for gate in self.gates:
            if gate.type == "INPUT" and gate.output is None:
                gate.output = False
    
    def reset_circuit(self):
    # Сброс всех значений
        for gate in self.gates:
            if gate.type == "INPUT":
                gate.output = False  # INPUT сбрасываем в 0
            else:
                gate.output = None   # Остальные в неизвестное состояние
    # Пересчитываем схему после сброса
        self.compute_circuit()
    
    def handle_events(self):
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                return False
            elif event.type == pygame.KEYDOWN:
                if event.key == pygame.K_ESCAPE:
                    return False
            
            elif event.type == pygame.MOUSEBUTTONDOWN:
                pos = pygame.mouse.get_pos()
                
                # Проверяем клик по списку элементов
                list_clicked = False
                if 40 <= pos[0] <= 540 and 100 <= pos[1] <= HEIGHT - 100:
                    list_clicked = True
                    y_offset = 140 + 120
                    for i, gate in enumerate(self.gates):
                        # Проверяем клик по строке элемента
                        if y_offset <= pos[1] <= y_offset + 50:
                            self.selected_gate = gate
                            
                            # Проверяем клик по кнопке удаления
                            if 480 <= pos[0] <= 520:
                                self.gates.remove(gate)
                                # Удаляем все соединения с этим элементом
                                self.connections = [conn for conn in self.connections 
                                                  if conn[0] != gate and conn[1] != gate]
                                self.selected_gate = None
                                self.compute_circuit()
                                break
                            
                        y_offset += 60
                
                # Проверяем клик по меню
                menu_x = WIDTH - 480
                menu_y = 140
                
                # Проверяем клик по кнопкам вентилей
                gate_types = ["AND", "OR", "NOT", "NAND", "NOR", "XOR", "INPUT", "OUTPUT"]
                button_height = 60
                button_width = 180
                
                gate_button_clicked = False
                for i, gate_type in enumerate(gate_types):
                    button_y = menu_y + 80 + i * (button_height + 20)
                    if (menu_x <= pos[0] <= menu_x + button_width and 
                        button_y <= pos[1] <= button_y + button_height):
                        new_gate = Gate(gate_type, 800, 500)
                        self.gates.append(new_gate)
                        self.selected_gate = new_gate
                        
                        # Устанавливаем значение по умолчанию для INPUT
                        if new_gate.type == "INPUT":
                            new_gate.output = False
                        
                        gate_button_clicked = True
                        break
                
                # Проверяем клик по кнопке Connect
                if not gate_button_clicked and hasattr(self, 'connect_rect') and self.connect_rect.collidepoint(pos):
                    self.connecting_mode = not self.connecting_mode
                    if not self.connecting_mode:
                        # Если выходим из режима соединения, сбрасываем выбранный элемент
                        self.connection_start = None
                        self.connection_start_pos = None
                
                # Проверяем клик по кнопке Compute
                if not gate_button_clicked and hasattr(self, 'compute_rect') and self.compute_rect.collidepoint(pos):
                    self.compute_circuit()
                
                # Проверяем клик по кнопке Reset
                if not gate_button_clicked and hasattr(self, 'reset_rect') and self.reset_rect.collidepoint(pos):
                    self.reset_circuit()
                
                # Проверяем клик по вентилю
                gate_clicked = False
                for gate in reversed(self.gates):
                    if gate.is_clicked(pos):
                        if self.connecting_mode:
                            # В режиме соединения
                            if self.connection_start is None:
                                # Выбираем первый элемент для соединения
                                if gate.type != "OUTPUT":  # У OUTPUT нет выхода
                                    self.connection_start = gate
                                    self.connection_start_pos = gate.get_output_connector()
                            else:
                                # Выбираем второй элемент для соединения
                                if gate != self.connection_start and gate.type != "INPUT":  # У INPUT нет входа
                                    # Определяем индекс входа
                                    input_index = 0
                                    if gate.type not in ["NOT", "INPUT", "OUTPUT"]:
                                        # Определяем ближайший вход
                                        pos1 = gate.get_input_connector(0)
                                        pos2 = gate.get_input_connector(1)
                                        dist1 = math.sqrt((pos[0]-pos1[0])**2 + (pos[1]-pos1[1])**2)
                                        dist2 = math.sqrt((pos[0]-pos2[0])**2 + (pos[1]-pos2[1])**2)
                                        input_index = 0 if dist1 < dist2 else 1
                                    
                                    # Создаем соединение
                                    new_connection = (self.connection_start, gate, input_index)
                                    if new_connection not in self.connections:
                                        self.connections.append(new_connection)
                                    
                                    # Сбрасываем режим соединения
                                    self.connecting_mode = False
                                    self.connection_start = None
                                    self.connection_start_pos = None
                                    self.compute_circuit()
                        else:
                            # Обычный режим - выбираем элемент
                            self.selected_gate = gate
                            gate.dragging = True
                            if gate.type == "INPUT":
                                # Переключаем значение входа
                                gate.output = not gate.output if gate.output is not None else True
                                self.compute_circuit()
                        
                        gate_clicked = True
                        break
                
                if not gate_clicked and event.button == 1 and not list_clicked and not gate_button_clicked:
                    # Основной клик на пустом месте - снимаем выделение
                    self.selected_gate = None
                    # Если в режиме соединения, сбрасываем выбранный элемент
                    if self.connecting_mode:
                        self.connection_start = None
                        self.connection_start_pos = None
            
            elif event.type == pygame.MOUSEBUTTONUP:
                if self.selected_gate:
                    self.selected_gate.dragging = False
            
            elif event.type == pygame.MOUSEMOTION:
                # Обновляем позицию временного соединения
                if self.connecting_mode and self.connection_start:
                    self.connection_start_pos = pygame.mouse.get_pos()
                
                if self.selected_gate and self.selected_gate.dragging:
                    self.selected_gate.x = event.pos[0] - self.selected_gate.width // 2
                    self.selected_gate.y = event.pos[1] - self.selected_gate.height // 2
            
            elif event.type == pygame.KEYDOWN:
                if event.key == pygame.K_c:
                    self.compute_circuit()
                elif event.key == pygame.K_r:
                    self.reset_circuit()
                elif event.key == pygame.K_BACKSPACE or event.key == pygame.K_DELETE:
                    if self.selected_gate:
                        self.gates.remove(self.selected_gate)
                        self.connections = [conn for conn in self.connections 
                                          if conn[0] != self.selected_gate and conn[1] != self.selected_gate]
                        self.selected_gate = None
                        self.compute_circuit()
        
        return True
    
    def draw(self):
        self.screen.fill(BG_COLOR)
        
        # Рисуем панели интерфейса
        self.draw_panels()
        
        # Рисуем соединения
        self.draw_connections()
        
        # Рисуем вентили
        for gate in self.gates:
            gate.draw(self.screen, self.small_font)
        
        # Рисуем меню
        self.draw_menu()
        
        # Рисуем список элементов
        self.draw_element_list()
        

        
        instruction_bg = pygame.Rect(WIDTH - 480, HEIGHT - 320, 440, 280)
        pygame.draw.rect(self.screen, PANEL_COLOR, instruction_bg, 0, 15)
        pygame.draw.rect(self.screen, BORDER_COLOR, instruction_bg, 2, 15)
        
        
        
        
        # Подсказка для режима соединения
        if self.connecting_mode:
            if self.connection_start:
                hint_text = "Select target gate for connection"
            else:
                hint_text = "Select source gate for connection"
            
            hint_bg = pygame.Rect(WIDTH//2 - 300, 100, 600, 60)
            pygame.draw.rect(self.screen, (59, 130, 246), hint_bg, 0, 15)
            pygame.draw.rect(self.screen, BORDER_COLOR, hint_bg, 2, 15)
            
            hint_render = self.font.render(hint_text, True, (255, 255, 255))
            hint_rect = hint_render.get_rect(center=(WIDTH//2, 130))
            self.screen.blit(hint_render, hint_rect)
        
        pygame.display.flip()
    
    def run(self):
        running = True
        while running:
            running = self.handle_events()
            self.draw()
            self.clock.tick(60)

if __name__ == "__main__":
    simulator = LogicGateSimulator()
    simulator.run()
    pygame.quit()
    sys.exit()