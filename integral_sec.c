#include <stdio.h>
#include <sys/time.h>

#define NUM_STEPS 2e9

int main() {
    double pi = 0.0;
    double step = 1.0 / (double)NUM_STEPS;
    double x;
    double sum = 0.0;

    struct timeval start, end;
    gettimeofday(&start, NULL); // Inicio del cronómetro

    for (unsigned long long i = 0; i < NUM_STEPS; i++) {
        x = (i + 0.5) * step;
        sum += 4.0 / (1.0 + x * x);
    }

    pi = step * sum;

    gettimeofday(&end, NULL); // Fin del cronómetro

    // Cálculo del tiempo en segundos
    double time_taken = (end.tv_sec - start.tv_sec) * 1e6;
    time_taken = (time_taken + (end.tv_usec - start.tv_usec)) * 1e-6;

    // Imprime únicamente el tiempo para facilitar la lectura del script
    printf("%f\n", time_taken);

    return 0;
}