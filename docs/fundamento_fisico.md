# Fundamento físico

Se modela un conjunto de cargas puntuales $q_i$ ubicadas en posiciones $\mathbf{r}_i = (x_i, y_i, z_i)$ en el espacio tridimensional (con $z_i = 0$ en el plano 2D), utilizando la ley de Coulomb. Las cargas se expresan en microcoulombs y las distancias en metros.

**Potencial electrostático** (principio de superposición):

$$V(\mathbf{r}) = k \sum_i \frac{q_i}{\sqrt{|\mathbf{r}-\mathbf{r}_i|^2 + \varepsilon^2}}$$

**Campo eléctrico**, con $\mathbf{E} = -\nabla V$:

$$\mathbf{E}(\mathbf{r}) = k \sum_i \frac{q_i\,(\mathbf{r}-\mathbf{r}_i)}{\left(|\mathbf{r}-\mathbf{r}_i|^2 + \varepsilon^2\right)^{3/2}}$$

donde $k = 8{,}9875\times10^{9}\ \text{N·m}^2/\text{C}^2$ y $\varepsilon$ es un parámetro de suavizado que evita la singularidad en la posición de cada carga. En el programa, $\varepsilon = 0{,}03\ \text{m}$. Esto hace que el potencial y el campo sean finitos incluso exactamente sobre una carga; cerca de ella, el resultado es una aproximación suavizada y no el valor singular del modelo ideal. A distancias mucho mayores que $\varepsilon$, el suavizado tiene un efecto pequeño.

**Líneas de campo (2D y 3D).** Se integra la ecuación $d\mathbf{r}/ds = \pm\,\mathbf{E}/|\mathbf{E}|$ con Runge-Kutta de orden 4 en calidad completa (y orden 2 durante el arrastre interactivo para mantener alta fluidez). En 2D, las semillas se distribuyen en circunferencias alrededor de cada carga; en 3D, sobre una esfera de Fibonacci para garantizar una distribución uniforme en todas las direcciones, con número proporcional a $|q_i|$. El signo es positivo para cargas positivas y negativo para cargas negativas. La integración termina al salir del dominio, al acercarse a otra carga o en puntos de campo casi nulo.

**Visualización del potencial.** Para representar en una misma escala zonas cercanas y lejanas a las cargas se aplica la transformación $\operatorname{arcsinh}(V/V_0)$, con $V_0 = k\,|q|_{\max}\,/\,1\,\text{m}$. En modo 3D el potencial se muestra sobre un plano de corte regulable $z = z_0$, con opción de relieve tridimensional $z = z_0 + h\,\tilde{V}(x, y, z_0)$ y curvas equipotenciales proyectadas sobre dicha superficie.
