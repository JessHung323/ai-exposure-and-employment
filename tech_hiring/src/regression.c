/* C11 ordinary least squares, HC3 standard errors, and five-fold prediction.
 * No external numerical library. Two-pass modified Gram-Schmidt QR avoids
 * forming normal equations for the least-squares solve. State-level tech hiring follow-up; training-only centering.
 */
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <math.h>
#include <stdint.h>
#include <errno.h>

#define MAX_N 5000
#define MAX_P 5
#define FOLDS 5

typedef struct { int id; double size, earnings, pretrend, y; } Row;
typedef struct {
    int p, n;
    double b[MAX_P], se[MAX_P], inv[MAX_P][MAX_P], mu[3];
} Fit;
static Row rows[MAX_N];
static int folds[MAX_N];
static const char *models[] = {"mean", "baseline", "with_pretrend"};

static void die(const char *s) { fprintf(stderr, "Error: %s\n", s); exit(EXIT_FAILURE); }
static int features(Row r, int model, double *x) {
    x[0] = 1.0;
    if (model == 0) return 1;
    x[1] = r.size; x[2] = r.earnings;
    if (model == 1) return 3;
    x[3] = r.pretrend;
    return 4;
}
static double predict(Fit f, Row r, int model) {
    double x[MAX_P], y = 0;
    features(r, model, x);
    for (int j = 1; j < f.p; ++j) x[j] -= f.mu[j-1];
    for (int j = 0; j < f.p; ++j) y += x[j] * f.b[j];
    return y;
}
static double leverage(Fit f, const double *x) {
    double h = 0;
    for (int j = 0; j < f.p; ++j)
        for (int k = 0; k < f.p; ++k) h += x[j] * f.inv[j][k] * x[k];
    return h;
}
static Fit fit_model(int n, int model, int excluded_fold, int robust) {
    Fit f = {0};
    double (*q)[MAX_P] = calloc((size_t)n, sizeof *q);
    double *y = calloc((size_t)n, sizeof *y);
    double R[MAX_P][MAX_P] = {{0}}, qty[MAX_P] = {0};
    double Ri[MAX_P][MAX_P] = {{0}};
    if (!q || !y) die("allocation failed");
    int train_n = 0;
    for (int i = 0; i < n; ++i) {
        if (excluded_fold >= 0 && folds[i] == excluded_fold) continue;
        f.mu[0] += rows[i].size; f.mu[1] += rows[i].earnings; f.mu[2] += rows[i].pretrend; ++train_n;
    }
    if (!train_n) die("empty training set");
    for (int j = 0; j < 3; ++j) f.mu[j] /= train_n;
    for (int i = 0; i < n; ++i) {
        if (excluded_fold >= 0 && folds[i] == excluded_fold) continue;
        f.p = features(rows[i], model, q[f.n]);
        for (int j = 1; j < f.p; ++j) q[f.n][j] -= f.mu[j-1];
        y[f.n++] = rows[i].y;
    }
    if (f.n <= f.p) die("not enough training rows");
    for (int j = 0; j < f.p; ++j) {
        double original = 0;
        for (int i = 0; i < f.n; ++i) original += q[i][j] * q[i][j];
        for (int pass = 0; pass < 2; ++pass) {
            for (int k = 0; k < j; ++k) {
                double dot = 0;
                for (int i = 0; i < f.n; ++i) dot += q[i][k] * q[i][j];
                R[k][j] += dot;
                for (int i = 0; i < f.n; ++i) q[i][j] -= dot * q[i][k];
            }
        }
        double norm = 0;
        for (int i = 0; i < f.n; ++i) norm += q[i][j] * q[i][j];
        norm = sqrt(norm);
        if (norm <= 1e-10 * fmax(1.0, sqrt(original))) die("rank-deficient design matrix");
        R[j][j] = norm;
        for (int i = 0; i < f.n; ++i) {
            q[i][j] /= norm;
            qty[j] += q[i][j] * y[i];
        }
    }
    for (int j = f.p - 1; j >= 0; --j) {
        double v = qty[j];
        for (int k = j + 1; k < f.p; ++k) v -= R[j][k] * f.b[k];
        f.b[j] = v / R[j][j];
    }
    for (int col = 0; col < f.p; ++col)
        for (int j = f.p - 1; j >= 0; --j) {
            double v = (j == col ? 1.0 : 0.0);
            for (int k = j + 1; k < f.p; ++k) v -= R[j][k] * Ri[k][col];
            Ri[j][col] = v / R[j][j];
        }
    for (int j = 0; j < f.p; ++j)
        for (int k = 0; k < f.p; ++k)
            for (int a = 0; a < f.p; ++a) f.inv[j][k] += Ri[j][a] * Ri[k][a];
    if (robust) {
        double variances[MAX_P] = {0};
        for (int i = 0; i < n; ++i) {
            if (excluded_fold >= 0 && folds[i] == excluded_fold) continue;
            double x[MAX_P], v[MAX_P] = {0};
            features(rows[i], model, x);
            for (int j = 1; j < f.p; ++j) x[j] -= f.mu[j-1];
            double h = leverage(f, x);
            if (h >= 1.0 - 1e-10) die("unit leverage prevents HC3 inference");
            double e = (rows[i].y - predict(f, rows[i], model)) / (1.0 - h);
            for (int j = 0; j < f.p; ++j) {
                for (int k = 0; k < f.p; ++k) v[j] += f.inv[j][k] * x[k];
                variances[j] += e * e * v[j] * v[j];
            }
        }
        for (int j = 0; j < f.p; ++j) f.se[j] = sqrt(variances[j]);
    }
    free(q); free(y);
    return f;
}
static FILE *output(const char *dir, const char *name) {
    char path[4096];
    if (snprintf(path, sizeof path, "%s/%s", dir, name) >= (int)sizeof path) die("output path too long");
    FILE *f = fopen(path, "w");
    if (!f) { perror(path); exit(EXIT_FAILURE); }
    return f;
}
static int read_rows(const char *path) {
    FILE *f = fopen(path, "r");
    if (!f) { perror(path); exit(EXIT_FAILURE); }
    char line[2048];
    if (!fgets(line, sizeof line, f) ||
        strcmp(line, "state_fips,log_tech_employment_2022,log_young_earnings_2022,pretrend_gap_logpoints,hiring_growth_gap_logpoints\n"))
        die("unexpected input header");
    int n = 0;
    while (fgets(line, sizeof line, f)) {
        if (n == MAX_N) die("more than 5000 observations");
        double vals[5]; char *p = line;
        for (int j = 0; j < 5; ++j) {
            char *end; errno = 0;
            vals[j] = strtod(p, &end);
            if (end == p || errno || !isfinite(vals[j])) die("invalid numeric input");
            if (j < 4) { if (*end != ',') die("expected five numeric columns"); p = end + 1; }
            else { while (*end == '\r' || *end == '\n' || *end == ' ') ++end;
                if (*end) die("unexpected extra column"); }
        }
        if (vals[0] != floor(vals[0]) || vals[0] < 1 || vals[0] > 56) die("invalid state FIPS code");
        rows[n] = (Row){(int)vals[0], vals[1], vals[2], vals[3], vals[4]};
        for (int i = 0; i < n; ++i) if (rows[i].id == rows[n].id) die("duplicate state");
        if (n && rows[n-1].id >= rows[n].id) die("input must be sorted by state FIPS");
        ++n;
    }
    if (ferror(f)) die("input read failed");
    fclose(f);
    if (n < 30) die("fewer than 30 observations");
    return n;
}
int main(int argc, char **argv) {
    if (argc != 3) { fprintf(stderr, "Usage: %s model_input.csv existing_output_directory\n", argv[0]); return 2; }
    int n = read_rows(argv[1]), order[MAX_N];
    uint32_t rng = 20261113u;
    for (int i = 0; i < n; ++i) order[i] = i;
    for (int i = n - 1; i > 0; --i) {
        rng = rng * 1664525u + 1013904223u;
        int j = (int)(rng % (uint32_t)(i + 1));
        int temp = order[i]; order[i] = order[j]; order[j] = temp;
    }
    for (int i = 0; i < n; ++i) folds[order[i]] = i % FOLDS;
    FILE *coeff = output(argv[2], "coefficients.csv");
    FILE *metrics = output(argv[2], "metrics.csv");
    FILE *preds = output(argv[2], "predictions.csv");
    FILE *fm = output(argv[2], "fold_metrics.csv");
    fprintf(coeff, "model,term,estimate,hc3_se,n,p\n");
    fprintf(metrics, "model,n,p,train_rmse,train_r2,cv_rmse,cv_mae,cv_r2\n");
    fprintf(preds, "model,state_fips,fold,actual,fitted,oof_prediction,residual,leverage,cooks_distance\n");
    fprintf(fm, "model,fold,n_test,rmse,mae\n");
    const char *terms[] = {"intercept_at_training_means", "log_tech_employment_2022", "log_young_earnings_2022", "pretrend_gap_logpoints"};
    double mean = 0, tss = 0;
    for (int i = 0; i < n; ++i) mean += rows[i].y / n;
    for (int i = 0; i < n; ++i) tss += (rows[i].y - mean) * (rows[i].y - mean);
    if (tss < 1e-15) die("constant response prevents R-squared calculation");
    for (int m = 0; m < 3; ++m) {
        Fit full = fit_model(n, m, -1, 1), cv[FOLDS];
        for (int k = 0; k < FOLDS; ++k) cv[k] = fit_model(n, m, k, 0);
        for (int j = 0; j < full.p; ++j)
            fprintf(coeff, "%s,%s,%.17g,%.17g,%d,%d\n", models[m], terms[j], full.b[j], full.se[j], n, full.p);
        double sse = 0, cv_sse = 0, cv_abs = 0;
        double fold_sse[FOLDS] = {0}, fold_abs[FOLDS] = {0}; int fold_n[FOLDS] = {0};
        for (int i = 0; i < n; ++i) {
            double e = rows[i].y - predict(full, rows[i], m); sse += e * e;
        }
        for (int i = 0; i < n; ++i) {
            double fitted = predict(full, rows[i], m), oof = predict(cv[folds[i]], rows[i], m);
            double e = rows[i].y - fitted, e_cv = rows[i].y - oof, x[MAX_P];
            features(rows[i], m, x);
            for (int j = 1; j < full.p; ++j) x[j] -= full.mu[j-1];
            double h = leverage(full, x);
            double cook = sse > 1e-15 ? e * e / (full.p * sse / (n - full.p)) * h / ((1-h)*(1-h)) : 0;
            cv_sse += e_cv * e_cv; cv_abs += fabs(e_cv);
            fold_sse[folds[i]] += e_cv * e_cv; fold_abs[folds[i]] += fabs(e_cv); ++fold_n[folds[i]];
            fprintf(preds, "%s,%d,%d,%.17g,%.17g,%.17g,%.17g,%.17g,%.17g\n", models[m], rows[i].id, folds[i], rows[i].y, fitted, oof, e, h, cook);
        }
        fprintf(metrics, "%s,%d,%d,%.17g,%.17g,%.17g,%.17g,%.17g\n", models[m], n, full.p, sqrt(sse/n), 1-sse/tss, sqrt(cv_sse/n), cv_abs/n, 1-cv_sse/tss);
        for (int k = 0; k < FOLDS; ++k)
            fprintf(fm, "%s,%d,%d,%.17g,%.17g\n", models[m], k, fold_n[k], sqrt(fold_sse[k]/fold_n[k]), fold_abs[k]/fold_n[k]);
        printf("%-14s n=%d  training R2=% .3f  out-of-fold RMSE=%.3f log points\n", models[m], n, 1-sse/tss, sqrt(cv_sse/n));
    }
    if (fclose(coeff) || fclose(metrics) || fclose(preds) || fclose(fm)) die("output write failed");
    return 0;
}
