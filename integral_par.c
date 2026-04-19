#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <omp.h>

#define NUM_STEPS 2e9

int main(int argc, char *argv[]) {
    // Recibir el número de hilos desde la terminal
    int num_threads = 1;
    if (argc > 1) {
        num_threads = atoi(argv[1]);
    }

    double pi = 0.0;
    double step = 1.0 / (double)NUM_STEPS;
    
    /* Padding para evitar false sharing (adaptado a líneas de caché de 64-128 bytes 
       frecuentes en arquitecturas ARM como los chips M1 Pro) */
     double sum[100][16];

    omp_set_num_threads(num_threads);

    double start_time = omp_get_wtime(); // Inicio del cronómetro

    #pragma omp parallel
    {
        int ID = omp_get_thread_num();
        int numthreads = omp_get_num_threads();
        double x;

        // Distribución cíclica de las iteraciones (SPMD - Single Program Multiple Data)
        for (int i = ID; i < NUM_STEPS; i += numthreads) {
            x = (i + 0.5) * step;
            sum[ID][0] += 4.0 / (1.0 + x * x);
        }
    }

    // Sumatoria final fuera de la región paralela
    double total_sum = 0.0;
    for (int i = 0; i < num_threads; i++) {
        total_sum += sum[i][0];
    }

    pi = step * total_sum;

    double end_time = omp_get_wtime(); // Fin del cronómetro OpenMP
    
    printf("%f\n", end_time - start_time);

    return 0;
}