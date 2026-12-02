// Практическая работа No5. Циклический избыточный код (CRC).
// Салий Владислав Павлович, ИКС-431, вариант 18.
// Порождающий полином варианта 18: G = x7+x6+x5+x4+x3+x2+x+1 = 11111111 (r = 7).
// Длина пакета N = 20 + 18 = 38 бит (п.1), затем N = 250 бит (п.4).
#include <bits/stdc++.h>
using namespace std;

static vector<int> from_str(const string& s){ vector<int> b; for(char c:s) b.push_back(c-'0'); return b; }
static string to_str(const vector<int>& b){ string s; for(int x:b) s += char('0'+x); return s; }

// Остаток от деления двоичного многочлена (work) на G методом XOR-вычитания.
static vector<int> poly_div_remainder(vector<int> work, const vector<int>& G){
    int r = (int)G.size() - 1;
    int n = (int)work.size();
    for(int i = 0; i <= n - (int)G.size(); ++i){
        if(work[i]){
            for(int j = 0; j < (int)G.size(); ++j) work[i+j] ^= G[j];
        }
    }
    return vector<int>(work.end() - r, work.end());
}

// CRC для данных: к data приписываем r нулей и делим на G.
static vector<int> compute_crc(const vector<int>& data, const vector<int>& G){
    int r = (int)G.size() - 1;
    vector<int> work = data;
    work.insert(work.end(), r, 0);
    return poly_div_remainder(work, G);
}

static bool is_zero(const vector<int>& rem){ for(int x:rem) if(x) return false; return true; }

// Проверка принятого пакета (data+CRC): остаток от деления на G. Ненулевой = ошибка.
static bool error_detected(const vector<int>& received, const vector<int>& G){
    return !is_zero(poly_div_remainder(received, G));
}

int main(){
    const vector<int> G = from_str("11111111");
    const int r = (int)G.size() - 1;   // 7
    cout << "================================================================\n";
    cout << " ПР No5. CRC. Вариант 18. G = x7+x6+x5+x4+x3+x2+x+1 = 11111111\n";
    cout << " Длина CRC (остатка) = r = " << r << " бит\n";
    cout << "================================================================\n";

    // --- Демонстрация алгоритма на примере из методички: data=100100, G=1101 ---
    {
        vector<int> ex_data = from_str("100100");
        vector<int> ex_G = from_str("1101");
        vector<int> ex_crc = compute_crc(ex_data, ex_G);
        cout << "\n[Пример из методички] data=100100, G=1101 -> CRC=" << to_str(ex_crc)
             << " (ожидалось 001)\n";
    }

    mt19937 rng(123456u);
    auto gen_bits = [&](int n){ vector<int> b(n); for(int i=0;i<n;++i) b[i]=rng()&1; return b; };

    // ================= п.1..3: N = 38 бит =================
    const int N1 = 20 + 18;
    vector<int> data1 = gen_bits(N1);
    vector<int> crc1  = compute_crc(data1, G);
    vector<int> tx1   = data1; tx1.insert(tx1.end(), crc1.begin(), crc1.end());

    cout << "\n-------------------- Пакет N = " << N1 << " бит (п.1-3) --------------------\n";
    cout << "Исходные данные      : " << to_str(data1) << "\n";
    cout << "Вычисленный CRC      : " << to_str(crc1) << "\n";
    cout << "Переданный (data+CRC): " << to_str(tx1) << "\n";
    cout << "Приём без искажений  : остаток = " << to_str(poly_div_remainder(tx1, G))
         << " -> " << (error_detected(tx1, G) ? "ОШИБКА" : "ошибок нет") << "\n";
    vector<int> bad1 = tx1; bad1[3] ^= 1;   // исказим 1 бит
    cout << "Искажён бит #3       : остаток = " << to_str(poly_div_remainder(bad1, G))
         << " -> " << (error_detected(bad1, G) ? "ОШИБКА ОБНАРУЖЕНА" : "не обнаружена") << "\n";

    // ================= п.4: N = 250 бит =================
    const int N2 = 250;
    vector<int> data2 = gen_bits(N2);
    vector<int> crc2  = compute_crc(data2, G);
    vector<int> tx2   = data2; tx2.insert(tx2.end(), crc2.begin(), crc2.end());

    cout << "\n-------------------- Пакет N = " << N2 << " бит (п.4) --------------------\n";
    cout << "Данные (первые 64)    : " << to_str(vector<int>(data2.begin(), data2.begin()+64)) << "...\n";
    cout << "Вычисленный CRC      : " << to_str(crc2) << "\n";
    cout << "Переданный (data+CRC): " << to_str(tx2) << "\n";
    cout << "Приём без искажений  : " << (error_detected(tx2, G) ? "ОШИБКА" : "ошибок нет") << "\n";

    // ================= п.5: свип одиночных ошибок =================
    int total = (int)tx2.size();          // 250 + 7 = 257
    int detected = 0, undetected = 0;
    for(int p = 0; p < total; ++p){
        vector<int> t = tx2; t[p] ^= 1;
        if(error_detected(t, G)) ++detected; else ++undetected;
    }
    cout << "\n-------------------- п.5: свип одиночных ошибок (257 позиций) --------------------\n";
    cout << "Обнаружено ошибок    : " << detected << " / " << total << "\n";
    cout << "Не обнаружено        : " << undetected << "\n";

    // ================= вероятность необнаруженной ошибки vs вес ошибки =================
    // k=1,2 - полный перебор; k>=3 - случайная выборка. Пишем CSV для графика.
    FILE* f = fopen("crc_sweep.csv", "w");
    fprintf(f, "weight,trials,undetected,prob\n");
    const long MAXT = 200000;
    for(int k = 1; k <= 8; ++k){
        long trials, undet = 0;
        if(k == 1){ trials = total; for(int i=0;i<total;++i){ vector<int> t=tx2; t[i]^=1; if(!error_detected(t,G)) ++undet; } }
        else if(k == 2){ trials=0; for(int i=0;i<total;++i)for(int j=i+1;j<total;++j){ vector<int> t=tx2; t[i]^=1; t[j]^=1; if(!error_detected(t,G)) ++undet; ++trials; } }
        else { trials = MAXT; mt19937 r2(777u+k);
            for(long s=0;s<trials;++s){ vector<int> t=tx2; uniform_int_distribution<int> D(0,total-1);
                for(int c=0;c<k;++c) t[D(r2)]^=1; if(!error_detected(t,G)) ++undet; } }
        double prob = (double)undet/(double)trials;
        fprintf(f, "%d,%ld,%ld,%.6f\n", k, trials, undet, prob);
        cout << "Вес ошибки k=" << k << ": испытаний=" << trials
             << ", необнаруженных=" << undet << ", P_необн=" << fixed << setprecision(6) << prob << "\n";
    }
    fclose(f);
    cout << "\nРезультаты свипа записаны в crc_sweep.csv\n";
    return 0;
}
