package main

import (
	"context"
	"encoding/json"
	"fmt"
	"math/rand"
	"os"
	"os/signal"
	"sync"
	"syscall"
	"time"
)

type Review struct {
	ID          int       `json:"id"`
	SKU         string    `json:"sku"`
	Marketplace string    `json:"marketplace"`
	Rating      int       `json:"rating"`
	Text        string    `json:"text"`
	Date        time.Time `json:"date"`
	Likes       int       `json:"likes"`
}

var reviewTexts = []string{
	"Отличный товар, рекомендую к покупке!",
	"Доставка быстрая, упаковка целая.",
	"Нормальный продукт за свои деньги.",
	"Немного не совпало с описанием, но в целом ок.",
	"Качество отличное, буду заказывать ещё.",
	"Товар пришёл бракованный, пришлось вернуть.",
	"Хороший продавец, быстро отправил.",
	"Не понравился запах, хотя материал неплохой.",
	"Всё супер, спасибо продавцу!",
	"Заказала второй раз, очень довольна.",
}

var skus = []string{"SKU-001", "SKU-002", "SKU-003", "SKU-004", "SKU-005"}

const (
	batchSize    = 20
	flushTimeout = 3 * time.Second
	bufferCap    = 100
)

func flushBatch(batch []Review, file *os.File) error {
	encoder := json.NewEncoder(file)
	for _, review := range batch {
		if err := encoder.Encode(review); err != nil {
			return err
		}
	}
	fmt.Printf("[FLUSH] Сброшено %d отзывов в файл\n", len(batch))
	return nil
}

func emulateEndpoint(ctx context.Context, url string, reviewsCh chan<- Review, wg *sync.WaitGroup) {
	defer wg.Done()

	baseTime := time.Date(2025, 1, 1, 0, 0, 0, 0, time.UTC)
	marketplace := "Wildberries"
	if url == "https://api.ozon.ru/reviews" {
		marketplace = "Ozon"
	}

	for i := 0; i < 20; i++ {
		select {
		case <-ctx.Done():
			fmt.Printf("[%s] Досрочное завершение по сигналу\n", url)
			return
		default:
		}

		sku := skus[rand.Intn(len(skus))]
		review := Review{
			ID:          rand.Intn(1_000_000) + i,
			SKU:         sku,
			Marketplace: marketplace,
			Rating:      rand.Intn(5) + 1,
			Text:        reviewTexts[rand.Intn(len(reviewTexts))],
			Date:        baseTime.Add(time.Duration(rand.Intn(365*2)) * 24 * time.Hour),
			Likes:       rand.Intn(500),
		}

		select {
		case reviewsCh <- review:
		case <-ctx.Done():
			fmt.Printf("[%s] Канал закрыт, прерываем отправку\n", url)
			return
		}

		select {
		case <-time.After(time.Duration(rand.Intn(50)+10) * time.Millisecond):
		case <-ctx.Done():
			return
		}
	}

	fmt.Printf("[%s] Сбор завершён, отправлено 20 отзывов\n", url)
}

func main() {
	rand.Seed(time.Now().UnixNano())

	urls := []string{
		"https://api.wildberries.ru/reviews",
		"https://api.ozon.ru/reviews",
	}

	ctx, cancel := context.WithCancel(context.Background())
	defer cancel()

	sigCh := make(chan os.Signal, 1)
	signal.Notify(sigCh, os.Interrupt, syscall.SIGTERM)

	reviewsCh := make(chan Review, bufferCap)
	var wg sync.WaitGroup

	for _, url := range urls {
		wg.Add(1)
		go emulateEndpoint(ctx, url, reviewsCh, &wg)
	}

	go func() {
		wg.Wait()
		close(reviewsCh)
	}()

	file, err := os.Create("reviews_graceful.json")
	if err != nil {
		panic(err)
	}
	defer file.Close()

	batch := make([]Review, 0, batchSize)
	ticker := time.NewTicker(flushTimeout)
	defer ticker.Stop()

	totalSaved := 0
	done := make(chan struct{})

	go func() {
		defer close(done)
		for {
			select {
			case review, ok := <-reviewsCh:
				if !ok {
					if len(batch) > 0 {
						if err := flushBatch(batch, file); err != nil {
							panic(err)
						}
						totalSaved += len(batch)
					}
					fmt.Printf("Всего сохранено отзывов: %d\n", totalSaved)
					return
				}
				batch = append(batch, review)
				if len(batch) >= batchSize {
					if err := flushBatch(batch, file); err != nil {
						panic(err)
					}
					totalSaved += len(batch)
					batch = batch[:0]
				}
			case <-ticker.C:
				if len(batch) > 0 {
					if err := flushBatch(batch, file); err != nil {
						panic(err)
					}
					totalSaved += len(batch)
					batch = batch[:0]
				}
			}
		}
	}()

	select {
	case sig := <-sigCh:
		fmt.Printf("\n[SHUTDOWN] Получен сигнал: %v. Завершаем работу...\n", sig)
		cancel()
		fmt.Println("[SHUTDOWN] Ожидаем завершения горутин и сброса буфера...")
	case <-done:
	}

	<-done
	fmt.Println("[SHUTDOWN] Программа корректно завершена. Все данные сохранены.")
}
