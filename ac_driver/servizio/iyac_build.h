/*
 * ac_driver/servizio/iyac_build.h
 * ===============================
 * Dati della build per un torneo e un giocatore (D197). Nel repository: tutto a zero (build di sviluppo: SESSIONE rifiutata con
 * IYAC_ERR_BUILD_SENZA_SEGRETO). Lo riscrive strumenti/costruisci.py per ogni download: torneo, segreto della build (chiave privata
 * ECDSA P-256, X||Y||d) mascherato con una maschera casuale diversa a ogni build, sale della build. Il segreto non resta da nessuna
 * altra parte: il server ne tiene solo l'impronta e la chiave pubblica.
 * Funzioni coperte: SPEC D.18 (#179, D197)
 */
#pragma once

#define IYAC_BUILD_TORNEO 0ull

static const unsigned char IyacBuildSegreto[96] = { 0 };
static const unsigned char IyacBuildMaschera[96] = { 0 };
static const unsigned char IyacBuildSale[32] = { 0 };
