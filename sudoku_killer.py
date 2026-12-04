import copy
import time

class KillerSudokuCSP:
    def __init__(self, jaulas, pistas_iniciales=None):
        """
        jaulas: lista de tuplas (suma_objetivo, [(fila, col), (fila, col), ...])
        pistas_iniciales: diccionario opcional {(fila, col): valor}
        """
        self.variables = [(r, c) for r in range(9) for c in range(9)]
        self.dominio = set(range(1, 10))
        self.VarDom = {v: self.dominio.copy() for v in self.variables}
        self.jaulas = jaulas
        self.Constraints = []
        self.nodos_explorados = 0

        if pistas_iniciales:
            for celda, valor in pistas_iniciales.items():
                self.VarDom[celda] = {valor}

        # 1. Suscribir restricciones estándar del Sudoku (9 Filas, 9 Columnas, 9 Cajas 3x3)
        for i in range(9):
            fila = [(i, c) for c in range(9)]
            columna = [(r, i) for r in range(9)]
            self.setConstraint(("TodosDiferentes", fila))
            self.setConstraint(("TodosDiferentes", columna))

        for br in range(0, 9, 3):
            for bc in range(0, 9, 3):
                caja = [(r, c) for r in range(br, br + 3) for c in range(bc, bc + 3)]
                self.setConstraint(("TodosDiferentes", caja))

        # 2. Suscribir restricciones propias del Sudoku Killer (Jaulas)
        for suma_obj, celdas in self.jaulas:
            self.setConstraint(("TodosDiferentes", celdas))
            self.setConstraint(("SumaJaula", celdas, suma_obj))

    def copy(self):
        return copy.deepcopy(self)

    def setConstraint(self, constraint):
        if constraint not in self.Constraints:
            self.Constraints.append(constraint)

    # --- MÉTODOS DE CONSISTENCIA ---

    def TodosDiferentes(self, variables):
        cambio = False
        valores_fijos = {list(self.VarDom[v])[0] for v in variables if len(self.VarDom[v]) == 1}

        for var in variables:
            if len(self.VarDom[var]) > 1:
                old_dom = self.VarDom[var].copy()
                self.VarDom[var].difference_update(valores_fijos)
                if old_dom != self.VarDom[var]:
                    cambio = True
        return cambio

    def SumaJaula(self, celdas, suma_objetivo):
        cambio = False
        n = len(celdas)

        if n == 1:
            celda = celdas[0]
            nuevo_dom = {suma_objetivo} if suma_objetivo in self.VarDom[celda] else set()
            if self.VarDom[celda] != nuevo_dom:
                self.VarDom[celda] = nuevo_dom
                return True
            return False

        dominios_celdas = [list(self.VarDom[c]) for c in celdas]
        valores_validos_por_celda = [set() for _ in range(n)]

        def buscar_combinaciones(idx, suma_actual, usados, comb_actual):
            restantes = n - idx
            if suma_actual > suma_objetivo:
                return
            if idx == n:
                if suma_actual == suma_objetivo:
                    for i, val in enumerate(comb_actual):
                        valores_validos_por_celda[i].add(val)
                return

            min_posible = suma_actual + sum(range(1, restantes + 1))
            max_posible = suma_actual + sum(range(10 - restantes, 10))
            if min_posible > suma_objetivo or max_posible < suma_objetivo:
                return

            for val in dominios_celdas[idx]:
                if val not in usados:
                    usados.add(val)
                    comb_actual.append(val)
                    buscar_combinaciones(idx + 1, suma_actual + val, usados, comb_actual)
                    comb_actual.pop()
                    usados.remove(val)

        buscar_combinaciones(0, 0, set(), [])

        for i, celda in enumerate(celdas):
            old_dom = self.VarDom[celda].copy()
            self.VarDom[celda].intersection_update(valores_validos_por_celda[i])
            if old_dom != self.VarDom[celda]:
                cambio = True

        return cambio

    def ConsitenciaGlobal(self):
        while True:
            cambio = False
            for restriction in self.Constraints:
                func_name = restriction[0]
                parametros = restriction[1:]
                func = getattr(self, func_name)
                if func(*parametros):
                    cambio = True
            if not cambio:
                break

    # --- VALIDACIÓN Y BÚSQUEDA (BACKTRACKING + HEURÍSTICA MRV) ---

    def es_solucion_completa(self):
        return all(len(self.VarDom[v]) == 1 for v in self.variables)

    def es_inconsistente(self):
        return any(len(self.VarDom[v]) == 0 for v in self.variables)

    def seleccionar_variable_MRV(self):
        """Heurística MRV (Minimum Remaining Values): elige la celda con menos candidatos posibles."""
        no_asignadas = [v for v in self.variables if len(self.VarDom[v]) > 1]
        return min(no_asignadas, key=lambda v: len(self.VarDom[v]))

    def backtracking(self):
        self.nodos_explorados += 1
        self.ConsitenciaGlobal()

        if self.es_inconsistente():
            return None, self.nodos_explorados

        if self.es_solucion_completa():
            solucion = {v: list(self.VarDom[v])[0] for v in self.variables}
            return solucion, self.nodos_explorados

        var_elegida = self.seleccionar_variable_MRV()

        for valor in sorted(list(self.VarDom[var_elegida])):
            nuevo_estado = self.copy()
            nuevo_estado.VarDom[var_elegida] = {valor}

            solucion, nodos_hijo = nuevo_estado.backtracking()
            self.nodos_explorados = nodos_hijo

            if solucion is not None:
                return solucion, self.nodos_explorados

        return None, self.nodos_explorados

    def verificar_solucion_total(self, solucion):
        """Comprueba que todas las filas, columnas, cajas 3x3 y jaulas sean 100% válidas."""
        for i in range(9):
            if len({solucion[(i, c)] for c in range(9)}) != 9:
                return False
            if len({solucion[(r, i)] for r in range(9)}) != 9:
                return False
        for br in range(0, 9, 3):
            for bc in range(0, 9, 3):
                if len({solucion[(r, c)] for r in range(br, br + 3) for c in range(bc, bc + 3)}) != 9:
                    return False
        for suma_obj, celdas in self.jaulas:
            valores = [solucion[c] for c in celdas]
            if len(set(valores)) != len(celdas) or sum(valores) != suma_obj:
                return False
        return True

    def imprimir_tablero(self, solucion=None):
        print("+-------+-------+-------+")
        for r in range(9):
            fila_str = "| "
            for c in range(9):
                if solucion:
                    val = str(solucion[(r, c)])
                else:
                    val = str(list(self.VarDom[(r, c)])[0]) if len(self.VarDom[(r, c)]) == 1 else "."
                fila_str += val + " "
                if (c + 1) % 3 == 0:
                    fila_str += "| "
            print(fila_str)
            if (r + 1) % 3 == 0:
                print("+-------+-------+-------+")


# ==============================================================================
# TABLERO EXACTO KL5JGSST DE SUDOKUMANIA.COM.AR (NIVEL MUY DIFÍCIL - VACÍO INICIAL)
# ==============================================================================
if __name__ == "__main__":
    jaulas_tablero = [
        # Fila 0 y adyacentes
        (8,  [(0, 0), (1, 0)]),
        (13, [(0, 1), (0, 2)]),
        (19, [(0, 3), (0, 4), (0, 5), (1, 5), (2, 5)]),
        (25, [(0, 6), (0, 7), (1, 6), (1, 7)]),
        (9,  [(0, 8), (1, 8)]),

        # Fila 1-2 y adyacentes
        (20, [(1, 1), (1, 2), (2, 1), (3, 1)]),
        (18, [(1, 3), (1, 4), (2, 4)]),
        (11, [(2, 0), (3, 0), (4, 0)]),
        (16, [(2, 2), (3, 2)]),
        (9,  [(2, 3), (3, 3)]),
        (11, [(2, 6), (2, 7), (2, 8)]),

        # Fila 3-4 y adyacentes
        (14, [(3, 4), (3, 5), (3, 6)]),
        (15, [(3, 7), (4, 7)]),
        (5,  [(3, 8), (4, 8)]),
        (6,  [(4, 1), (4, 2)]),
        (10, [(4, 3), (5, 3)]),
        (16, [(4, 4), (4, 5)]),
        (17, [(4, 6), (5, 6), (6, 6)]),

        # Fila 5-6 y adyacentes
        (16, [(5, 0), (6, 0)]),
        (5,  [(5, 1), (6, 1)]),
        (7,  [(5, 2), (6, 2)]),
        (14, [(5, 4), (5, 5), (6, 5)]),
        (17, [(5, 7), (5, 8), (6, 8)]),

        # Fila 6-7-8 y adyacentes
        (9,  [(6, 3), (6, 4)]),
        (8,  [(6, 7), (7, 6), (7, 7)]),
        (11, [(7, 0), (7, 1)]),
        (12, [(7, 2), (7, 3)]),
        (13, [(7, 4), (8, 4)]),
        (17, [(7, 5), (8, 5), (8, 6)]),
        (13, [(7, 8), (8, 7), (8, 8)]),
        (11, [(8, 0), (8, 1)]),
        (10, [(8, 2), (8, 3)])
    ]

    # Verificación automática de integridad (81 celdas únicas y suma total = 405)
    celdas_totales = [c for _, celdas in jaulas_tablero for c in celdas]
    assert len(celdas_totales) == 81 and len(set(celdas_totales)) == 81, "Error en celdas"
    assert sum(s for s, _ in jaulas_tablero) == 405, f"Error en suma total: {sum(s for s, _ in jaulas_tablero)}"

    inicio = time.time()
    killer_csp = KillerSudokuCSP(jaulas_tablero)

    print("0. Tablero inicial (vacío, solo restricciones de jaulas):")
    killer_csp.imprimir_tablero()

    print("\n1. Aplicando Consistencia Global inicial...")
    killer_csp.ConsitenciaGlobal()
    resueltas = sum(1 for v in killer_csp.variables if len(killer_csp.VarDom[v]) == 1)
    print(f"Celdas resueltas únicamente por consistencia: {resueltas} de 81")
    killer_csp.imprimir_tablero()

    print("\n2. Ejecutando Backtracking con heurística MRV...")
    solucion, nodos = killer_csp.backtracking()
    fin = time.time()

    if solucion and killer_csp.verificar_solucion_total(solucion):
        print("\n¡Tablero KL5JGSST resuelto y verificado al 100%!")
        killer_csp.imprimir_tablero(solucion)
        print(f"Nodos/estados explorados en Backtracking: {nodos}")
        print(f"Tiempo total de ejecución: {fin - inicio:.4f} segundos")
    else:
        print("No se encontró solución.")