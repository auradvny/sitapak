-- --------------------------------------------------------
-- Host:                         127.0.0.1
-- Versi server:                 8.0.30 - MySQL Community Server - GPL
-- OS Server:                    Win64
-- HeidiSQL Versi:               12.1.0.6537
-- --------------------------------------------------------

/*!40101 SET @OLD_CHARACTER_SET_CLIENT=@@CHARACTER_SET_CLIENT */;
/*!40101 SET NAMES utf8 */;
/*!50503 SET NAMES utf8mb4 */;
/*!40103 SET @OLD_TIME_ZONE=@@TIME_ZONE */;
/*!40103 SET TIME_ZONE='+00:00' */;
/*!40014 SET @OLD_FOREIGN_KEY_CHECKS=@@FOREIGN_KEY_CHECKS, FOREIGN_KEY_CHECKS=0 */;
/*!40101 SET @OLD_SQL_MODE=@@SQL_MODE, SQL_MODE='NO_AUTO_VALUE_ON_ZERO' */;
/*!40111 SET @OLD_SQL_NOTES=@@SQL_NOTES, SQL_NOTES=0 */;


-- Membuang struktur basisdata untuk sitapak_db
CREATE DATABASE IF NOT EXISTS `sitapak_db` /*!40100 DEFAULT CHARACTER SET utf8mb4 COLLATE utf8mb4_0900_ai_ci */ /*!80016 DEFAULT ENCRYPTION='N' */;
USE `sitapak_db`;

-- membuang struktur untuk table sitapak_db.tb_data_panen
CREATE TABLE IF NOT EXISTS `tb_data_panen` (
  `id` int unsigned NOT NULL AUTO_INCREMENT,
  `kecamatan_id` int unsigned NOT NULL,
  `komoditas_id` int unsigned NOT NULL,
  `tahun` year NOT NULL,
  `jumlah_produksi` decimal(20,6) unsigned DEFAULT NULL,
  `luas_panen` decimal(20,6) unsigned DEFAULT NULL,
  `created_at` timestamp NULL DEFAULT CURRENT_TIMESTAMP,
  `updated_at` timestamp NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
  `is_banned` tinyint unsigned NOT NULL DEFAULT '0',
  PRIMARY KEY (`id`),
  UNIQUE KEY `Index 2` (`kecamatan_id`,`komoditas_id`,`tahun`) USING BTREE,
  KEY `FK__tb_komoditas` (`komoditas_id`),
  KEY `FK_tb_data_panen_tb_periode_publikasi` (`tahun`),
  CONSTRAINT `FK__tb_kecamatan` FOREIGN KEY (`kecamatan_id`) REFERENCES `tb_kecamatan` (`id`) ON DELETE RESTRICT ON UPDATE CASCADE,
  CONSTRAINT `FK__tb_komoditas` FOREIGN KEY (`komoditas_id`) REFERENCES `tb_komoditas` (`id`) ON DELETE RESTRICT ON UPDATE CASCADE,
  CONSTRAINT `FK_tb_data_panen_tb_periode_publikasi` FOREIGN KEY (`tahun`) REFERENCES `tb_periode_panen` (`tahun`) ON DELETE RESTRICT ON UPDATE CASCADE
) ENGINE=InnoDB AUTO_INCREMENT=2599 DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;

-- Pengeluaran data tidak dipilih.

-- membuang struktur untuk table sitapak_db.tb_detail_prediksi
CREATE TABLE IF NOT EXISTS `tb_detail_prediksi` (
  `id` int unsigned NOT NULL AUTO_INCREMENT,
  `simulasi_id` int unsigned NOT NULL,
  `tahun` year NOT NULL,
  `produktivitas` float NOT NULL,
  `batas_bawah` float DEFAULT NULL,
  `batas_atas` float DEFAULT NULL,
  `jenis_data` enum('Data Aktual','Proyeksi ARIMA') NOT NULL,
  `created_at` timestamp NULL DEFAULT CURRENT_TIMESTAMP,
  `updated_at` timestamp NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
  `is_banned` tinyint unsigned NOT NULL DEFAULT '0',
  PRIMARY KEY (`id`),
  KEY `FK__tb_simulasi_prediksi` (`simulasi_id`),
  CONSTRAINT `FK__tb_simulasi_prediksi` FOREIGN KEY (`simulasi_id`) REFERENCES `tb_simulasi_prediksi` (`id`) ON DELETE CASCADE ON UPDATE CASCADE
) ENGINE=InnoDB AUTO_INCREMENT=169 DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;

-- Pengeluaran data tidak dipilih.

-- membuang struktur untuk table sitapak_db.tb_detail_zonasi
CREATE TABLE IF NOT EXISTS `tb_detail_zonasi` (
  `id` int unsigned NOT NULL AUTO_INCREMENT,
  `simulasi_id` int unsigned NOT NULL,
  `kecamatan_id` int unsigned NOT NULL,
  `luas_lahan` float unsigned NOT NULL,
  `produktivitas` float unsigned NOT NULL,
  `ketinggian` float unsigned NOT NULL,
  `nama_klaster` varchar(50) NOT NULL,
  `is_medoid` tinyint unsigned NOT NULL DEFAULT '0',
  `created_at` timestamp NULL DEFAULT CURRENT_TIMESTAMP,
  `updated_at` timestamp NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
  `is_banned` tinyint unsigned NOT NULL DEFAULT '0',
  PRIMARY KEY (`id`),
  KEY `FK__tb_simulasi_zonasi` (`simulasi_id`) USING BTREE,
  KEY `FK__tb_kecamatan1` (`kecamatan_id`) USING BTREE,
  CONSTRAINT `FK__tb_kecamatan1` FOREIGN KEY (`kecamatan_id`) REFERENCES `tb_kecamatan` (`id`) ON DELETE RESTRICT ON UPDATE CASCADE,
  CONSTRAINT `FK__tb_simulasi_zonasi` FOREIGN KEY (`simulasi_id`) REFERENCES `tb_simulasi_zonasi` (`id`) ON DELETE CASCADE ON UPDATE CASCADE
) ENGINE=InnoDB AUTO_INCREMENT=56 DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;

-- Pengeluaran data tidak dipilih.

-- membuang struktur untuk table sitapak_db.tb_kategori
CREATE TABLE IF NOT EXISTS `tb_kategori` (
  `id` int unsigned NOT NULL AUTO_INCREMENT,
  `kategori` varchar(50) CHARACTER SET utf8mb4 COLLATE utf8mb4_0900_ai_ci NOT NULL,
  `created_at` timestamp NULL DEFAULT CURRENT_TIMESTAMP,
  `u[dated_at` timestamp NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
  `is_banned` tinyint unsigned NOT NULL DEFAULT '0',
  PRIMARY KEY (`id`)
) ENGINE=InnoDB AUTO_INCREMENT=2 DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;

-- Pengeluaran data tidak dipilih.

-- membuang struktur untuk table sitapak_db.tb_kecamatan
CREATE TABLE IF NOT EXISTS `tb_kecamatan` (
  `id` int unsigned NOT NULL AUTO_INCREMENT,
  `nama` varchar(50) NOT NULL,
  `ketinggian_mdpl` float DEFAULT NULL,
  `created_at` timestamp NULL DEFAULT CURRENT_TIMESTAMP,
  `updated_at` timestamp NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
  `is_banned` tinyint unsigned NOT NULL DEFAULT '0',
  PRIMARY KEY (`id`),
  UNIQUE KEY `Index 2` (`nama`)
) ENGINE=InnoDB AUTO_INCREMENT=28 DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;

-- Pengeluaran data tidak dipilih.

-- membuang struktur untuk table sitapak_db.tb_komoditas
CREATE TABLE IF NOT EXISTS `tb_komoditas` (
  `id` int unsigned NOT NULL AUTO_INCREMENT,
  `kategori_id` int unsigned NOT NULL,
  `nama` varchar(50) NOT NULL,
  `icon` varchar(50) DEFAULT NULL,
  `deskripsi` text,
  `created_at` timestamp NULL DEFAULT CURRENT_TIMESTAMP,
  `updated_at` timestamp NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
  `is_banned` tinyint unsigned NOT NULL DEFAULT '0',
  PRIMARY KEY (`id`),
  UNIQUE KEY `Index 3` (`nama`),
  KEY `FK_tb_komoditass_tb_kategori` (`kategori_id`),
  CONSTRAINT `FK_tb_komoditass_tb_kategori` FOREIGN KEY (`kategori_id`) REFERENCES `tb_kategori` (`id`) ON DELETE RESTRICT ON UPDATE CASCADE
) ENGINE=InnoDB AUTO_INCREMENT=8 DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;

-- Pengeluaran data tidak dipilih.

-- membuang struktur untuk table sitapak_db.tb_luas_lahan
CREATE TABLE IF NOT EXISTS `tb_luas_lahan` (
  `id` int unsigned NOT NULL AUTO_INCREMENT,
  `kecamatan_id` int unsigned NOT NULL,
  `tahun` year NOT NULL,
  `sawah_irigasi` float unsigned DEFAULT NULL,
  `sawah_tadah_hujan` float unsigned DEFAULT NULL,
  `bksawah_tegalan_ladang` float unsigned DEFAULT NULL,
  `created_at` timestamp NULL DEFAULT CURRENT_TIMESTAMP,
  `updated_at` timestamp NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
  `is_banned` tinyint(1) NOT NULL DEFAULT '0',
  PRIMARY KEY (`id`),
  UNIQUE KEY `Index 2` (`kecamatan_id`,`tahun`),
  CONSTRAINT `FK__tb_kecamatan2` FOREIGN KEY (`kecamatan_id`) REFERENCES `tb_kecamatan` (`id`) ON DELETE RESTRICT ON UPDATE CASCADE
) ENGINE=InnoDB AUTO_INCREMENT=434 DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;

-- Pengeluaran data tidak dipilih.

-- membuang struktur untuk table sitapak_db.tb_periode_panen
CREATE TABLE IF NOT EXISTS `tb_periode_panen` (
  `id` int unsigned NOT NULL AUTO_INCREMENT,
  `tahun` year NOT NULL,
  `created_at` timestamp NULL DEFAULT CURRENT_TIMESTAMP,
  `updated_at` timestamp NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
  `is_banned` tinyint unsigned NOT NULL DEFAULT '0',
  PRIMARY KEY (`id`),
  UNIQUE KEY `Index 2` (`tahun`)
) ENGINE=InnoDB AUTO_INCREMENT=17 DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;

-- Pengeluaran data tidak dipilih.

-- membuang struktur untuk table sitapak_db.tb_simulasi_prediksi
CREATE TABLE IF NOT EXISTS `tb_simulasi_prediksi` (
  `id` int unsigned NOT NULL AUTO_INCREMENT,
  `id_user_pengaju` int unsigned NOT NULL,
  `komoditas_id` int unsigned NOT NULL,
  `periode_historis` varchar(50) NOT NULL,
  `periode_prediksi` varchar(50) NOT NULL,
  `model_arima` varchar(50) NOT NULL,
  `mape` float DEFAULT NULL,
  `rmse` float DEFAULT NULL,
  `proyeksi_tren` varchar(50) DEFAULT NULL,
  `status_persetujuan` enum('Draft','Menunggu','Disetujui','Ditolak','Diarsipkan') CHARACTER SET utf8mb4 COLLATE utf8mb4_0900_ai_ci NOT NULL DEFAULT 'Draft',
  `catatan_kabid` text,
  `is_published` tinyint unsigned NOT NULL DEFAULT '0',
  `created_at` timestamp NULL DEFAULT CURRENT_TIMESTAMP,
  `updated_at` timestamp NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
  `is_banned` tinyint unsigned NOT NULL DEFAULT '0',
  PRIMARY KEY (`id`),
  KEY `FK__tb_user2` (`id_user_pengaju`),
  KEY `FK__tb_komoditas2` (`komoditas_id`) USING BTREE,
  CONSTRAINT `FK__tb_komoditas2` FOREIGN KEY (`komoditas_id`) REFERENCES `tb_komoditas` (`id`) ON DELETE RESTRICT ON UPDATE CASCADE,
  CONSTRAINT `FK__tb_user2` FOREIGN KEY (`id_user_pengaju`) REFERENCES `tb_user` (`id`) ON DELETE RESTRICT ON UPDATE CASCADE
) ENGINE=InnoDB AUTO_INCREMENT=17 DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;

-- Pengeluaran data tidak dipilih.

-- membuang struktur untuk table sitapak_db.tb_simulasi_zonasi
CREATE TABLE IF NOT EXISTS `tb_simulasi_zonasi` (
  `id` int unsigned NOT NULL AUTO_INCREMENT,
  `id_user_pengaju` int unsigned NOT NULL,
  `tahun_basis_data` varchar(50) NOT NULL DEFAULT 'CURRENT_TIMESTAMP',
  `jumlah_k` int unsigned NOT NULL,
  `silhouette_score` float DEFAULT NULL,
  `davies_bouldin_index` float DEFAULT NULL,
  `status_persetujuan` enum('Draft','Menunggu','Disetujui','Ditolak','Diarsipkan') CHARACTER SET utf8mb4 COLLATE utf8mb4_0900_ai_ci NOT NULL DEFAULT 'Menunggu',
  `catatan_kabid` text,
  `is_published` tinyint unsigned NOT NULL DEFAULT '0',
  `created_at` timestamp NULL DEFAULT CURRENT_TIMESTAMP,
  `updated_at` timestamp NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
  `is_banned` tinyint unsigned NOT NULL DEFAULT '0',
  PRIMARY KEY (`id`),
  KEY `FK__tb_user` (`id_user_pengaju`),
  CONSTRAINT `FK__tb_user` FOREIGN KEY (`id_user_pengaju`) REFERENCES `tb_user` (`id`) ON DELETE RESTRICT ON UPDATE CASCADE
) ENGINE=InnoDB AUTO_INCREMENT=10 DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;

-- Pengeluaran data tidak dipilih.

-- membuang struktur untuk table sitapak_db.tb_user
CREATE TABLE IF NOT EXISTS `tb_user` (
  `id` int unsigned NOT NULL AUTO_INCREMENT,
  `role_id` int unsigned NOT NULL,
  `nama` varchar(100) NOT NULL,
  `username` varchar(50) NOT NULL,
  `email` varchar(100) NOT NULL,
  `password` varchar(255) NOT NULL,
  `nik` char(16) DEFAULT NULL,
  `nip` varchar(20) DEFAULT NULL,
  `jabatan` varchar(50) DEFAULT NULL,
  `foto` varchar(255) CHARACTER SET utf8mb4 COLLATE utf8mb4_0900_ai_ci DEFAULT NULL,
  `telp` varchar(15) DEFAULT NULL,
  `is_active` tinyint unsigned NOT NULL DEFAULT '1',
  `created_at` timestamp NULL DEFAULT CURRENT_TIMESTAMP,
  `updated_at` timestamp NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
  `is_banned` tinyint unsigned NOT NULL DEFAULT '0',
  PRIMARY KEY (`id`),
  UNIQUE KEY `Index 2` (`email`,`nik`,`nip`,`username`) USING BTREE,
  KEY `FK__tb_user_role` (`role_id`),
  CONSTRAINT `FK__tb_user_role` FOREIGN KEY (`role_id`) REFERENCES `tb_user_role` (`id`) ON DELETE RESTRICT ON UPDATE CASCADE
) ENGINE=InnoDB AUTO_INCREMENT=3 DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;

-- Pengeluaran data tidak dipilih.

-- membuang struktur untuk table sitapak_db.tb_user_access_menu
CREATE TABLE IF NOT EXISTS `tb_user_access_menu` (
  `id` int unsigned NOT NULL AUTO_INCREMENT,
  `role_id` int unsigned NOT NULL,
  `menu_id` int unsigned NOT NULL,
  `created_at` timestamp NULL DEFAULT CURRENT_TIMESTAMP,
  `updated_at` timestamp NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
  `is_banned` tinyint unsigned NOT NULL DEFAULT '0',
  PRIMARY KEY (`id`),
  KEY `FK_tb_user_access_menu_tb_user_role` (`role_id`),
  KEY `FK_tb_user_access_menu_tb_user_menu` (`menu_id`),
  CONSTRAINT `FK_tb_user_access_menu_tb_user_menu` FOREIGN KEY (`menu_id`) REFERENCES `tb_user_menu` (`id`) ON DELETE RESTRICT ON UPDATE CASCADE,
  CONSTRAINT `FK_tb_user_access_menu_tb_user_role` FOREIGN KEY (`role_id`) REFERENCES `tb_user_role` (`id`) ON DELETE RESTRICT ON UPDATE CASCADE
) ENGINE=InnoDB AUTO_INCREMENT=10 DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;

-- Pengeluaran data tidak dipilih.

-- membuang struktur untuk table sitapak_db.tb_user_menu
CREATE TABLE IF NOT EXISTS `tb_user_menu` (
  `id` int unsigned NOT NULL AUTO_INCREMENT,
  `menu` varchar(50) NOT NULL,
  `created_at` timestamp NULL DEFAULT CURRENT_TIMESTAMP,
  `updated_at` timestamp NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
  `is_banned` tinyint unsigned NOT NULL DEFAULT '0',
  PRIMARY KEY (`id`)
) ENGINE=InnoDB AUTO_INCREMENT=9 DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;

-- Pengeluaran data tidak dipilih.

-- membuang struktur untuk table sitapak_db.tb_user_role
CREATE TABLE IF NOT EXISTS `tb_user_role` (
  `id` int unsigned NOT NULL AUTO_INCREMENT,
  `role` varchar(50) NOT NULL,
  `created_at` timestamp NULL DEFAULT CURRENT_TIMESTAMP,
  `updated_at` timestamp NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
  `is_banned` tinyint unsigned NOT NULL DEFAULT '0',
  PRIMARY KEY (`id`)
) ENGINE=InnoDB AUTO_INCREMENT=3 DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;

-- Pengeluaran data tidak dipilih.

-- membuang struktur untuk table sitapak_db.tb_user_sub_menu
CREATE TABLE IF NOT EXISTS `tb_user_sub_menu` (
  `id` int unsigned NOT NULL AUTO_INCREMENT,
  `menu_id` int unsigned NOT NULL,
  `title` varchar(100) NOT NULL,
  `url` varchar(100) NOT NULL,
  `icon` varchar(50) NOT NULL,
  `is_active` tinyint unsigned NOT NULL DEFAULT '1',
  `created_at` timestamp NULL DEFAULT CURRENT_TIMESTAMP,
  `updated_at` timestamp NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
  `is_banned` tinyint unsigned NOT NULL DEFAULT '0',
  PRIMARY KEY (`id`),
  KEY `FK__tb_user_menu` (`menu_id`),
  CONSTRAINT `FK__tb_user_menu` FOREIGN KEY (`menu_id`) REFERENCES `tb_user_menu` (`id`) ON DELETE RESTRICT ON UPDATE CASCADE
) ENGINE=InnoDB AUTO_INCREMENT=16 DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;

-- Pengeluaran data tidak dipilih.

/*!40103 SET TIME_ZONE=IFNULL(@OLD_TIME_ZONE, 'system') */;
/*!40101 SET SQL_MODE=IFNULL(@OLD_SQL_MODE, '') */;
/*!40014 SET FOREIGN_KEY_CHECKS=IFNULL(@OLD_FOREIGN_KEY_CHECKS, 1) */;
/*!40101 SET CHARACTER_SET_CLIENT=@OLD_CHARACTER_SET_CLIENT */;
/*!40111 SET SQL_NOTES=IFNULL(@OLD_SQL_NOTES, 1) */;
