// El lanzador nativo verifica el paquete incorporado antes de abrir el asistente.
package main

import (
	"archive/zip"
	"bytes"
	"crypto/ed25519"
	"crypto/sha256"
	_ "embed"
	"encoding/base64"
	"fmt"
	"io"
	"os"
	"os/exec"
	"path/filepath"
	"runtime"
)

//go:embed contenido.zip
var payload []byte

var publicKey, signature string

func launch() error {
	key, err := base64.StdEncoding.DecodeString(publicKey)
	if err != nil || len(key) != ed25519.PublicKeySize {
		return fmt.Errorf("clave de distribución inválida")
	}
	signed, err := base64.StdEncoding.DecodeString(signature)
	checksum := sha256.Sum256(payload)
	if err != nil || !ed25519.Verify(key, checksum[:], signed) {
		return fmt.Errorf("firma del instalador inválida")
	}
	folder, err := os.MkdirTemp("", "margen-")
	if err != nil {
		return fmt.Errorf("no se pudo preparar la carpeta temporal: %w", err)
	}
	defer os.RemoveAll(folder)
	packageName := filepath.Join(folder, "contenido.zip")
	if err = os.WriteFile(packageName, payload, 0600); err != nil {
		return fmt.Errorf("no se pudo preparar el paquete: %w", err)
	}
	archive, err := zip.NewReader(bytes.NewReader(payload), int64(len(payload)))
	if err != nil {
		return fmt.Errorf("paquete dañado: %w", err)
	}
	for _, item := range archive.File {
		if !filepath.IsLocal(item.Name) || !item.Mode().IsRegular() {
			return fmt.Errorf("archivo fuera del inventario")
		}
		if err := extract(folder, item); err != nil {
			return fmt.Errorf("no se pudo extraer el asistente: %w", err)
		}
	}
	interpreter := "runtime/bin/python3.13"
	if runtime.GOOS == "windows" {
		interpreter = "runtime/pythonw.exe"
	}
	arguments := []string{"-I", "-B", filepath.Join(folder, ".agents", "scripts", "escritorio.py"), "--paquete", packageName}
	if len(os.Args) == 2 && os.Args[1] == "--ensayo" {
		if runtime.GOOS == "windows" {
			interpreter = "runtime/python.exe"
		}
		arguments = append(arguments, "--ensayo")
	}
	command := exec.Command(filepath.Join(folder, interpreter), arguments...)
	command.Dir = folder
	command.Stdout = os.Stdout
	command.Stderr = os.Stderr
	if err := command.Run(); err != nil {
		return fmt.Errorf("no se pudo iniciar el asistente: %w", err)
	}
	return nil
}

func extract(folder string, item *zip.File) error {
	target := filepath.Join(folder, item.Name)
	if err := os.MkdirAll(filepath.Dir(target), 0700); err != nil {
		return err
	}
	source, err := item.Open()
	if err != nil {
		return err
	}
	defer source.Close()
	output, err := os.OpenFile(target, os.O_WRONLY|os.O_CREATE|os.O_EXCL, 0700)
	if err != nil {
		return err
	}
	_, copyError := io.Copy(output, source)
	closeError := output.Close()
	if copyError != nil {
		return copyError
	}
	return closeError
}

func main() {
	if err := launch(); err != nil {
		fmt.Fprintln(os.Stderr, "Margen. Falló la instalación. Revisá el espacio y descargá una copia nueva.", err)
		os.Exit(1)
	}
}
